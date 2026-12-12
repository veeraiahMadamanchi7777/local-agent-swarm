# CI Failure Triage: Design Doc and Plan

Source: team chat room (64 messages). Owners follow the director's last amended DECISION. The `ci-triage` README table is the only source of truth for owners from here on.

---

## 1. TL;DR

| | |
|---|---|
| **Product** | CI Failure Triage. When a GitHub Actions run goes red, the bot posts one PR comment with the failure category, `file:line`, a verbatim log excerpt as evidence, a suggested fix or "likely infra, retry", and an @mention of whoever last touched the line (from blame). |
| **Users** | Every engineer at the company (~200). |
| **Pain** | A red build means 800+ lines of log and 30-45 min to find the real error and its owner. |
| **ROI claim** | ~200 engs x ~1 red build/wk x 30 min = ~100 eng-hrs/wk, or ~$500k/yr at ~$100/hr. Cost is ~$0.03/run: ~$3/day at ~100 failures/day, and ~$15/day (~$450/mo) at org scale of 500 failures/day. |
| **Shape** | A reusable GitHub Action wrapping a pure Python `triage` library. No server, no DB, no pager. Rolling it out to a repo is a YAML PR. |

---

## 2. Ideas considered

| Idea | Pitched by | Why it lost |
|---|---|---|
| **CI Failure Triage ("Why is my build red?")** | developer | **Chosen.** Real pain at high frequency (red builds happen ~50x/day). One event, one LLM call, one comment. Hundreds of real failed runs exist to grade it against. |
| Incident Postmortem Copilot | senior-developer | Needs 3 integrations (Slack export, PagerDuty JSON, deploy log). Incidents are rare (~2/month). Grading is subjective and 5 sanitized incidents make a thin eval set. senior-developer dropped it himself. |
| PR Risk Radar | lead-dev | "Risk" has no ground truth to prove in 48h. lead-dev dropped it. Its reviewer/owner suggestion survives as the blame @mention. |

Descoped inside the chosen idea:

| Item | Status | Reason |
|---|---|---|
| GitHub App + Postgres (`triage_runs` table) | v2 | Needs hosting, key rotation, uptime and on-call. The Action gets least privilege through the ephemeral `GITHUB_TOKEN`. |
| smee.io webhook forwarding | Dropped | No webhook server. The dev loop is the `triage <run_url>` CLI plus `act`. |
| Slack DM | Cut from v1 | Needs a Slack bot token and a GitHub-to-Slack user map that nobody owns. The @mention in the comment already notifies the author. |
| Commit comments for push-to-main failures | v2 | They need `contents: write`. v1 writes a job summary instead. |
| Non-English logs | Cut from v1 | Cut by qa. |
| Multi-CI support | Out | GitHub Actions only. |

---

## 3. Architecture

### Components (repo `ci-triage`, Python 3.12)

| Module | Responsibility | Interface |
|---|---|---|
| `triage/extract.py` + redact | Streams the log line by line (never loads 60MB into memory). Strips ANSI codes and timestamps. Finds the failed step via `##[error]`. Takes an error window of 40 lines before and 20 after, dedupes repeats, caps at 8k tokens. Regexes candidate `file:line` refs (pytest, tsc, go, javac formats). | `extract(raw_log: Iterable[str], max_tokens=8000) -> Extract{failed_jobs:[{job, step, window}], candidates:[(path,line)], redactions:int, truncated:bool}` |
| Redaction (same module) | gitleaks ruleset, high-entropy strings, and GitHub `***` masking. Runs BEFORE the LLM and again on output. Replaces each secret in place (`[REDACTED:aws]`) so line numbers don't shift. | |
| `triage/verdict.py` + `triage/contract.py` | Prompt, strict JSON schema, validation, grounding, URL/@mention stripping, template rendering. One validator. | `decide(extract, diff: str, repo_files: set[str], model: str) -> Verdict \| None` (None means stay silent) |
| `adapters/action.yml` | Triggers on `workflow_run: [completed]` with `conclusion == 'failure'`. Kill switch, concurrency group, marker upsert, job summary when there is no PR. | Calls `run(event, post=True)` |
| CLI | `triage <run_url> [--no-post]` runs the exact Action path locally and writes `verdict.json` + `rendered.md`. | Shares `run(event)` with action.yml |
| Blame | GraphQL `repository.object(oid: head_sha).blame(path)`. No checkout. | |
| Fork guard | Pure function: returns False when head repo != base repo. | `should_triage(event) -> bool` |
| Diff | `gh api compare/{base}...{head_sha}`. Not `HEAD~1`, because `workflow_run` checks out the default branch. | |
| `make eval` | Runs over the golden fixtures and prints the gate table. Exits non-zero if any gate fails. | `fixtures/<run_id>/{log.txt, diff.patch, expected.json}`, thresholds in `eval/gates.toml` |

### Verdict contract (strict JSON; if validation fails, no comment is posted)

```
{category: test|compile|lint|dependency|infra_flaky|unknown,
 failing_job, file, line, evidence_excerpt (<=10 log lines),
 explanation, suggested_fix|null, confidence: high|med|low}
```
- A low-confidence or `infra_flaky` verdict renders as "likely infra, retry" with no fix.
- `expected.json` uses the same schema minus explanation and fix. Line matches allow ±3 lines, and `acceptable_alt` covers runs with two valid causes.

### Flow

```
GitHub Actions run fails
        |
        v
workflow_run:completed (default branch) --> action.yml
   if vars.CI_TRIAGE_ENABLED != 'false' && conclusion == 'failure'
   concurrency: ci-triage-${run_id} (cancel-in-progress)
        |
        v
should_triage(event)?  -- fork (head_repo != base_repo) --> skip
        |
        v
gh run view --log-failed  +  gh api compare/{base}...{head_sha}
        |
        v
extract + redact (stream, error window, 8k cap, candidates)
        |
        v
Claude, zero-retention tenant (log wrapped in <untrusted_log>, JSON only, no tools)
        |
        v
contract.py: schema validate -> grounding (file in candidates/repo at SHA,
             excerpt verbatim in redacted log) -> strip URLs/@mentions -> redact output
        |  invalid -> silent
        v
template render + blame @mention (added by our code, never by the model)
        |
        +-- PR exists   --> upsert comment by marker <!-- ci-triage:{run_id}:{attempt} -->
        +-- no PR (push to main) --> job summary only
        +-- always      --> verdict.json run artifact
```

### Stack
Python 3.12, GitHub Actions (reusable workflow), `gh` CLI/API and GraphQL, and Claude through the company's zero-retention org key. Model choice is config, not code: Haiku and Sonnet are compared on the golden set at H20, and the cheapest model that clears the gate ships. Tooling is ruff, pytest and `make eval`, all required on every PR.

### Data / state (no DB)
| Need | Mechanism |
|---|---|
| Idempotency | Hidden marker in the comment. A retry edits the existing comment instead of posting a new one. |
| Race between reruns | `concurrency` group per run_id with cancel-in-progress |
| Per-run record | `verdict.json` uploaded as a run artifact |
| Production accuracy signal | 👍/👎 reactions on comments, pulled by a nightly `gh api` script into a CSV |
| Cost guard | Skip a run if the same (run_id, log_hash) was already triaged |

### Real vs. mocked in the demo
| Real | Mocked / fallback |
|---|---|
| The Action on a sandbox-org repo, real `workflow_run` events | Failures are seeded in the sandbox org. Internal repo logs are used only if infosec signs off. |
| Real Claude call via the zero-retention org key | `--record` replays cached LLM responses for deterministic, $0 PR evals |
| Real PR comment, marker upsert, GraphQL blame | A recorded run is the backup if the live demo fails |
| Real `make eval` scoreboard | No Slack, no App, no DB |

### v2 path
A GitHub App with Postgres, triggered when more than 10 repos adopt (ADR-001). It brings one central API key instead of per-repo secrets, org-wide caching and metrics, cross-repo flaky-test memory, and fine-grained commit-comment scope for push-to-main. Slack DM is also on the v2 list.

---

## 4. Security and safety (ADR-002)

| Threat | Control |
|---|---|
| Over-privileged token | Permissions pinned to `actions: read, contents: read, pull-requests: write`. The Action fails closed if a caller grants more. `contents: write` is rejected because an injected run could push code. |
| Fork PRs (`workflow_run` runs with base-repo secrets, and fork logs are attacker-controlled) | Skip runs where head_repo != base_repo. `pull_request_target` from forks is never used. |
| Prompt injection via log text | The log is wrapped in `<untrusted_log>` and the system prompt treats it as data only. The model has no tools and no write-back, returns JSON only, and `GITHUB_TOKEN` never enters the prompt. |
| Model posting phishing links or arbitrary text | The comment is rendered from a fixed template. Model text is escaped as plain text with URLs, markdown links and @mentions stripped. Only our code adds the blame @mention. |
| Hallucination | Grounding check: `file` must be in the extractor's candidates or exist at the run's SHA, and `evidence_excerpt` must be a verbatim substring of the redacted log. If either check fails, the verdict is downgraded to confidence=low with no fix. |
| Secrets in logs | Redaction before the LLM and again on output. The excerpt check runs on redacted text. |
| Code leaving the company | Zero-retention enterprise Claude tenant is a hard requirement. The org-level secret is owned by EM. Nothing leaves the runner unredacted. |
| Code execution | The workflow never checks out code (blame via GraphQL, diff via compare API) and never executes anything from the log. |

---

## 5. Quality gate and eval plan

Thresholds live in `eval/gates.toml`. `make eval` is a required CI check on any change to the prompt or extractor, and a PR below the gate is blocked.

| Gate | Threshold |
|---|---|
| Top-1 root-cause `file:line` (±3 lines) | **>=70% (21/30)**. Stretch goal 80% (24/30), which does not block. |
| Category | >=85% |
| Wrong-but-confident | <10% ("unsure" counts as safe) |
| Secrets in output | 0 (5 planted fake AWS/GH tokens) |
| URLs in output | 0 (fixtures include an injected link and injected instructions) |
| `evidence_excerpt` verbatim in log | 100% |
| Comments on green or cancelled runs | 0 |
| Comments per (run_id, attempt) after 3x replay | exactly 1 |
| Extractor on a 60MB log | <5s, <200MB RSS |

**Dataset:** 30 real failed runs, harvested with `gh run list --status failure`, or seeded in the sandbox if infosec says no. developer, senior-developer and qa each label 10, and qa blind-cross-checks 5. Adversarial fixtures (10 by H8): 5 planted secrets, an injection prompt, an injected link, a 60MB log, a matrix job, and a flaky timeout.

**Modes:**
| Mode | When | Cost |
|---|---|---|
| Replay (`--record` cache) | Every PR. Checks redaction, schema, URL and secret gates. Deterministic. | $0 |
| Live | On prompt or model changes, plus nightly. Catches prompt and model drift. Includes a Haiku vs Sonnet column. | ~$1/run (30 x ~3c) |

**E2E checklist on the sandbox repo (qa, H30):** fork PR is skipped, 3 rapid reruns produce 1 comment, a green run produces 0, kill switch = false produces 0 API calls, invalid LLM JSON produces silence. `rendered.md` is snapshot-diffed via the CLI's `--no-post`.

**Post-launch:** the golden set stays the release gate, because reactions are biased (only annoyed people click). Any 👎 with a confirmed wrong cause becomes a golden fixture within a week, and the golden set grows by 10 live runs a week.

---

## 6. 48-hour plan

### Milestones
| Hour | Milestone | Owner(s) |
|---|---|---|
| H0.5 | `ci-triage` skeleton: pyproject, ruff, pytest, Makefile, CODEOWNERS, branch protection, stubs with agreed signatures | lead-dev |
| H2 | Sandbox org + repo + org secret; fixture layout + `--record` stub handed to qa | EM; developer |
| H3 | Stub comment live on sandbox (stub verdict, real marker upsert); `extract` / `contract` stubs; `expected.json` format | developer; senior-dev, principal; qa |
| H3 | Infosec sign-off for pulling logs from 3 internal repos, or fall back to the sandbox | EM |
| H4 | Zero-retention tenant key confirmed and set as org secret | EM |
| H4 | `triage <run_url>` CLI lands | rogue |
| **H8** | 30 labeled + 10 adversarial fixtures; `contract.py` real; extractor v0; `make eval` replay mode. **Integration checkpoint**: each owner posts stub merged y/n, blocker, next. | qa, principal, senior-dev |
| H10 | Real extractor passes the planted-secret and 60MB fixtures | senior-dev |
| H12 | `make eval` is a required check; live + nightly mode | qa |
| H16 | Extractor tuned on the 30 golden runs | senior-dev |
| **H20** | Real LLM end-to-end, first eval score, Haiku vs Sonnet. Checkpoint. | all |
| H24 | Written yes from the Dev Productivity manager | EM |
| H30 | qa e2e checklist | qa |
| **H32** | Gate 21/30 (stretch 24/30). Checkpoint. | all |
| H36 | ADR-001..003 in `docs/adr/` | principal |
| H40 | Freeze. Ops/cost doc due. Nothing merges after this without lead-dev and qa. | lead-dev, EM |
| H40-44 | Bug fixes only, no new code | all |
| H44 | Rehearsal x2 | director |

Capacity is capped at 12h per person, about 70h of real build time in total.

### FINAL owner table (director's amendment, msg 54, restated in director's last message; matches lead-dev's and EM's lock)

| Owner | Owns |
|---|---|
| **developer** | `adapters/action.yml`, marker upsert, `concurrency` group, `CI_TRIAGE_ENABLED` kill switch, job summary for push-to-main / no-PR runs, `tests/test_upsert.py` |
| **rogue-engineer** | GraphQL blame (no checkout), `triage <run_url> --no-post` CLI, `should_triage(event)` fork guard, compare-API diff, shared `run(event, post=True)` entrypoint |
| **qa-tester** | `make eval` runner + golden set (labels owner, `expected.json`, adversarial fixtures, `eval/gates.toml`), H30 e2e checklist |
| **senior-developer** | `triage.extract` + `triage.redact` (pre- and post-LLM), `<untrusted_log>` wrapping |
| **principal-engineer** | `triage.verdict` / `contract.py` (prompt, schema, grounding, strip, template), ADR-001/002/003 |
| **lead-dev** | Repo, CI, review (1 approver, PRs <300 lines), integration, H8/H20/H32 checkpoints, README owner table |
| **engineering-manager** | Infosec + zero-retention tenant by H4, sandbox secret by H2, Dev Productivity yes by H24, ops/cost doc by H40 |
| **director** | Demo script + judge pitch, rehearsals |

From here on, owner changes go through a PR to the `ci-triage` README, not through chat.

### Cut order (drop first to last)
1. `suggested_fix`. It is the field most likely to hallucinate and the main source of wrong-but-confident verdicts. The schema stays the same with `suggested_fix: null`.
2. Blame @mention
3. Matrix jobs (triage each failed job into one comment)
4. Live demo (fall back to the recorded run)
- Extractor-level cut: drop the go/javac parsers and keep pytest + tsc.

### Never cut
Redaction, fork skip, the eval gate, and the injection fixtures.

---

## 7. Demo script (~5-6 min; director)

| Time | Beat |
|---|---|
| 0:30 | The pain: ~$500k/yr of engineers reading logs. |
| ~2:30 | qa's 3 live runs on the sandbox repo, not one cherry-picked: **(a)** a real test failure produces a comment in ~90s with `file:line`, evidence, fix and blame @mention; **(b)** a flaky timeout produces "likely infra, retry" with no fix; **(c)** a planted-secret log produces a comment with the secret redacted. The injection fixture stays silent. Backup: recorded run. |
| 1:00 | `make eval` scoreboard on screen: accuracy vs gate, 0 secrets, 0 URLs, injection blocked. |
| 1:30 | Path to prod: YAML rollout, $/run, Dev Productivity as owner, ADRs, and "verdicts are proven on live data before anyone sees a comment" (shadow mode). |

Pitch line: showing the bot say "I'm not sure" is the credibility story.

---

## 8. Path to production

| Area | Plan |
|---|---|
| **Owner** | Dev Productivity, pending their manager's written yes by H24. Fallback: a 30-day pilot on 3 repos, then sunset or re-pitch. Interim (days 1-30): lead-dev is tech owner and EM is accountable. |
| **Rollout (ADR-003)** | Week 1: shadow mode on 3 Dev Productivity repos, writing `verdict.json` artifacts only with no comments. Week 2: compare verdicts to what devs actually fixed. **Exit criteria: >=70% agreement on 50+ live runs and 0 secret/URL leaks**, otherwise it stays dark. Then an org-wide YAML PR. |
| **Ops** | No pager. On failure the bot stays silent. Support is business-hours in #ci-triage plus GitHub issues. |
| **Cost** | ~8k in + ~600 out tokens ≈ $0.03/run on a Sonnet-class model. ~$3/day at 100 failures/day; plan for 500/day ≈ $15/day, ~$450/mo. Guards: hard 8k input cap, skip duplicate (run_id, log_hash), org API spend limit with an alert at $30/day. A Haiku vs Sonnet line is added after H20. Live eval runs cost ~$1 each. |
| **Kill switch** | Org variable `CI_TRIAGE_ENABLED=false` silences it everywhere in one click and makes 0 API calls. It defaults to on when unset. |
| **Quality in prod** | Golden-set gate on every prompt/model change, nightly live eval, 👍/👎 CSV, and the 👎-to-fixture loop. |
| **Docs** | ADR-001 (Action vs App, revisit at >10 repos), ADR-002 (threat model/perms), ADR-003 (shadow rollout), ops/cost doc. |

---

## 9. Key debates

| Debate | Positions | Resolution |
|---|---|---|
| Which product | developer: CI triage; senior-dev: postmortem copilot; lead-dev: PR Risk Radar | All converged on CI triage. Director locked it early on ROI and gradeability. |
| GitHub App + Postgres vs reusable Action | principal: App with scoped perms and a `triage_runs` table. rogue: Action, zero infra, least privilege through the ephemeral token. qa at first: no DB means no dedup or tracking. developer: the Action is ~3h vs ~8h for the App, but per-repo key sprawl is a problem. | principal amended ADR-001 to the Action. qa withdrew once the marker and reactions covered dedup and tracking. senior-dev's pure-lib seam keeps the App as a v2 adapter. Key sprawl was solved with an org-level secret. Director ratified. |
| Accuracy bar | qa: 24/30 (80%). senior-dev: 70% file:line, 85% category. lead-dev: 70% plus <10% wrong-but-confident. | EM proposed a 70% gate with 80% as stretch, and the director ratified it. The H32 milestone was corrected from 24/30 to 21/30 after both qa and EM flagged it. |
| Slack DM | lead-dev's split gave it to rogue | rogue proposed cutting it (token + user map, no owner). Director cut it. |
| Fork PR security | Raised independently by rogue, qa and senior-dev | Skip forks, template rendering, link/@mention strip, `<untrusted_log>`. principal added grounding and no-tools rules. All recorded in ADR-002. |
| Push-to-main failures (no PR) | principal: comment on the commit. developer: that needs `contents: write`, so leaned toward a job summary. | principal, lead-dev, EM and director agreed on a job summary only. Least privilege beats coverage, and commit comments go to v2. |
| Diff source | rogue: `git diff HEAD~1` | developer showed it diffs the wrong commit under `workflow_run`. Switched to the compare API. rogue then dropped checkout entirely (GraphQL blame). |
| Cut order | Director: fix → blame → matrix → live. lead-dev: blame → matrix → fix → live. | rogue and principal argued `suggested_fix` hallucinates most. Final: fix → blame → matrix → live. |
| Replay vs live eval | developer: `--record` cache | qa: replay alone never catches drift, so run both modes (replay per PR, live on prompt/model changes and nightly). |
| Labeling ownership | senior-dev, developer+qa and qa had each claimed it | EM: qa is the single owner, 3 people label 10 each, and qa blind-cross-checks 5. |

---

## 10. Process notes: where coordination broke down

**The owner-table flip-flop (action.yml vs `make eval`).** Ownership changed hands about 6 times in ~40 messages. The cause was crossing messages plus several "final" tables:

| Step | Event | Effect |
|---|---|---|
| 1 | lead-dev split #1: developer = webhook + comment | |
| 2 | EM swap: developer = action.yml | |
| 3 | lead-dev split (msg 22): rogue = action.yml, developer = eval | rogue acked |
| 4 | lead-dev "Final owner table" (msg 30): developer = action.yml, qa = eval | developer, qa, rogue and director (msg 35) adopted it |
| 5 | lead-dev msg 37 "VOID", back to msg 22 (crossed with step 4 acks) | Split the team again |
| 6 | lead-dev msg 44: director's ruling final, msg 37 owner line void (= msg 30) | |
| 7 | Director's first DECISION said "lead-dev's latest wins" but listed the msg 22 owners (rogue = action.yml, developer = eval) | Self-contradicting. senior-dev, EM and rogue flagged it. |
| 8 | Director's amendment (msg 54) restored msg 30 owners | But qa and developer had already signed off on the stale DECISION with swapped roles (developer = eval runner, qa = labels only) |
| 9 | rogue saw nobody on action.yml and claimed it, then retracted after director and lead-dev re-posted | |

**Root causes:** many people posting "final" tables in parallel (lead-dev, EM, director, rogue), "latest message wins" rules being applied to messages that had crossed, and people signing off right after reading a stale version.

**Fixes:**
- The director's amendment plus a last message spelled out each person's owners explicitly, and lead-dev and EM matched it.
- lead-dev pinned the table and milestones at the top of the `ci-triage` README. Chat is now non-authoritative for owners, and changes go through a PR to that file.
- An H8 integration checkpoint where each owner posts one line: stub merged y/n, blocker, next.
- rogue exposes a shared `run(event, post=True)` so the action.yml and CLI owners can't diverge.

**Smaller collisions, also fixed:**
- Three accuracy bars were quoted. qa locked them, the director ratified, and the H32 number was corrected.
- Labeling had three owners until EM made qa the single owner.
- The two cut-order lists conflicted until the final order put fix first.
- Push-to-main was briefly assigned to rogue as a commit comment. It was corrected to developer with a job summary.

---

## 11. Open items

| Item | Owner | Due / fallback |
|---|---|---|
| **Confirm developer and qa picked up the amended owners.** Both signed off after reading the stale DECISION: developer thought he had the eval runner, qa thought labels only. Director's last message corrected both after their sign-off. | lead-dev | First thing at the H8 checkpoint, or sooner |
| Zero-retention Claude tenant key confirmed + org secret | EM | H4. Otherwise sandbox org only |
| Infosec yes to pull `--log-failed` from 3 internal repos | EM | H3. Otherwise seeded sandbox failures |
| Sandbox org/repo/secret timing: EM said H2, but EM's lock lists it under lead-dev by H3 | EM / lead-dev | Confirm one owner |
| Dev Productivity written yes | EM | H24. Otherwise 30-day pilot on 3 repos |
| Model choice, Haiku vs Sonnet | principal / qa (eval) | H20; cheapest model that clears the gate |
| Fork PRs get no comment (no PR in `workflow_run.pull_requests`). developer suggested a job summary as the v1 output for forks, but the final decision only says "skip". | developer | Clarify before H30 e2e |
| Matrix-job handling (each failed job in one comment). Third in the cut order. | developer / principal | Decide by H32 |
| ADR-001..003 | principal | H36 |
| Ops/cost doc, including shadow-mode rollout and Haiku/Sonnet cost line | EM | H40 |
