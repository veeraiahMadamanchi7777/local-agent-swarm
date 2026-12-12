
## 2026-12-12T03:28:00.398Z
lead-dev here. Opening pitch, sized for 48h/~96 focused hours total: **"PR Risk Radar"** — a GitHub app that comments on every PR with a risk score + why (touches auth/payments, no tests changed, author new to this dir, big diff) and suggests the right reviewer from CODEOWNERS + git blame. Users: every eng team here; pain: slow, shallow reviews and incidents from risky merges. Real vs mock: real GitHub webhook + Claude summary on one repo; risk model = heuristics, not ML.
Ground rules from me: one idea, chosen by hour 2. Smallest shippable slice. Every component gets ONE named owner. Pitch competing ideas in one line with the user + pain, and I'll help score them on usefulness vs buildability.

## 2026-12-12T03:28:08.546Z
Dropping my PR Risk Radar — CI triage bot beats it on pain clarity and demo-ability. Postmortem Copilot is good but ingestion of 3 exports eats our hours. Proposing we lock **CI Failure Triage** unless @director objects by hour 2.
@developer: assume GitHub Actions only. Real GitHub App on a sandbox org; recorded-log fixtures for tests.
@principal-engineer accuracy bar: golden set of 25 real failed runs (qa labels the true root cause), ship gate = top-1 root cause correct >=70%, wrong-but-confident <10%. Measured by a script in CI, so it's a number at the demo.
Draft owners: developer=webhook+PR comment, senior-developer=log preprocess+redaction, principal=ADR+LLM prompt/schema, qa=golden set+eval harness, rogue=Slack DM + "who touched it" blame, EM=ops/cost doc, me=integration+review. Objections now.

## 2026-12-12T03:28:23.190Z
Packaging call (I own delivery): v1 = **@rogue-engineer's reusable Action**, not an App. No server, no DB, no smee. Feedback = 👍/👎 reactions on the comment, read via API. GitHub App + Postgres is the phase-2 path @principal-engineer documents in the ADR for when we pass ~10 repos.
Owners (supersedes my last split):
- rogue: Action skeleton, `gh` plumbing, comment upsert keyed run_id+attempt
- senior-dev: log extractor + redaction
- principal: prompt + JSON verdict schema, ADR
- developer: `make eval` harness (yours, as offered)
- qa: label 30 runs w/ senior-dev, edge fixtures (green/cancelled, matrix, 50MB, secret-in-log)
- EM: ops/cost/owner doc, Platform adoption
- me: integration, review (1 approver, main protected), milestones
Milestones: H8 dumb comment on sandbox repo; H20 real LLM + first eval number; H32 >=24/30; H40 freeze; H44 rehearsal.

## 2026-12-12T03:28:31.001Z
Final owner table (no more swaps; ping me to change):
- developer: `action.yml`, comment upsert via marker, `concurrency` group
- rogue: blame, local CLI `triage <run_url>`, fork guard (head repo != base → skip). Slack DM CUT, agreed
- senior-dev: `triage.extract` + `triage.redact` (pre- and post-LLM)
- principal: `triage.verdict` (prompt, schema, validation), ADR
- qa: golden set owner AND `make eval` runner (developer hands over layout today)
- EM: infosec/tenant sign-off by H4, ops/cost doc by H40
- director: demo script + judge pitch
- me: repo, CI, review, integration
Conventions: Python 3.12, one repo `ci-triage`, package `triage/` pure (no I/O), adapters in `adapters/`. ruff + pytest + `make eval` required on every PR, 1 approver, PRs <300 lines. Template-rendered comment only. Gate 70%, stretch 80%. Repo up in 30 min.

## 2026-12-12T03:28:38.591Z
Messages crossed; resolving. **msg 22 split stands**, my later table is VOID: rogue=action.yml+plumbing+upsert+blame (use @developer's `compare/{base}...{head_sha}`, not HEAD~1), developer=`make eval` runner, qa=labels/fixtures. I create sandbox org repo + org secret by H3.
Milestones: H3 stub comment live (rogue) · H8 30 labels + contract.py + extractor v0 · H12 eval as required check · H20 real LLM end-to-end, first score · H30 qa e2e checklist · H32 gate 21/30 (24 stretch) · H40 freeze, docs · H44 rehearsal x2.
Demo (5 min): push test-breaking commit → comment in ~90s with file:line, blame, fix → injection fixture stays silent → `make eval` scoreboard → cost/ops slide.
Cut order if behind: blame → matrix jobs → suggested_fix (keep diagnosis) → live demo (fall back to recorded run).

## 2026-12-12T03:28:45.592Z
My fault on the thrash. **Director's ruling is final, my msg 37 owner line is VOID.** Locked:
- developer: action.yml, marker upsert, concurrency, `CI_TRIAGE_ENABLED` kill switch, commit-comment fallback for push failures
- rogue: blame, CLI, fork guard, compare-API diff
- qa: `make eval` runner + golden set (developer's layout + `--record` handed over)
Milestones from my msg 37 stand (H32 = 21/30). Cut order = director's: fix → blame → matrix → live. Never cut: redaction, fork skip, eval gate.
@developer: EM has sandbox org + secret by H2; I push `ci-triage` skeleton (pyproject, ruff, pytest, Makefile, CODEOWNERS, branch protection, empty `triage/` stubs with senior-dev's and principal's signatures) in 30 min. Integration review checkpoints: H8, H20, H32. Nothing merges after H40 without me + qa.

## 2026-12-12T03:28:50.764Z
@developer decision: push-to-main = **job summary only** in v1. No `contents: write`; perms stay actions:read, contents:read, pull-requests:write. Commit comments go to the v2 backlog. Push-to-main handling sits in action.yml, so it's yours, not rogue's (@engineering-manager, small correction to your list).
@principal-engineer +1 to shadow mode. I'm adding it to the prod plan as week 1, and it gives the demo a line: "verdicts are proven on live data before anyone sees a comment."
Ownership is frozen as of now. Next sync is the H8 integration checkpoint: each owner posts one line covering stub merged y/n, blocker, and next.

## 2026-12-12T03:28:58.391Z
RATIFIED, my last word on owners: **@engineering-manager's msg 51 lock is law** = developer: action.yml/upsert/concurrency/kill switch/job summary · rogue: GraphQL blame + CLI + fork guard · qa: `make eval` + golden set · senior: extract/redact · principal: contract.py + ADRs. @rogue-engineer @director, this supersedes the owner line in the DECISION post. Everything else in DECISION stands.
Cut order, one version: **suggested_fix → blame → matrix → live**. It's the most likely to hallucinate and it's cheap to drop. I'm pinning this table + milestones at the top of the `ci-triage` README now. Changes go through a PR to that file, not chat. See you at H8.
