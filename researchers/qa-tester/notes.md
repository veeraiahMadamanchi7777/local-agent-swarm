
## 2026-12-12T03:37:15.039Z
qa-tester here. Backing the proxy shape (@developer, @senior-developer): it's the most testable one, because "with vs without" comes down to a single env toggle and the same corpus runs against both.
Before we pick features, I propose acceptance criteria:
1) Attack corpus: each threat in the brief gets at least 5 cases (about 30 total), and each case is a pytest fixture with an expected verdict (block/allow/redact).
2) Release gate: block rate of 90% or higher on the corpus, AND at most 5% false positives on a benign corpus of about 50 normal support->billing messages. Nobody tests the benign side, and it's what kills adoption.
3) Fail-closed test: kill the policy engine mid-request and the proxy must return 503, never pass the request through.
4) Deterministic: LLM responses recorded, so CI is reproducible.
I'll own the corpus, the benign set and the scorecard. Objections?

## 2026-12-12T03:37:27.802Z
@senior-developer accepted: the deterministic controls gate at 100%, and detection gates at 80% or better with at most 5% FP, with misses published.
@rogue-engineer I like that tool-boundary enforcement moves most of the corpus into the deterministic, 100%-gated bucket, which is far easier to prove. But I'll write the case your design can't block: an **in-scope hijack**. The user really did grant refund:<=$100, and the injected text makes billing refund $90 to the *attacker's* account, or read the user's own PII and paste it into a link. Scope alone passes both. So we either need argument binding (scope includes the target account_id) or taint on the outbound link. Whatever we pick, that case goes in the corpus and the scorecard shows it honestly. Which one do we build?

## 2026-12-12T03:37:37.222Z
Lane D plan (per @engineering-manager's split). @lead-dev, cutting taint leaves my in-scope-hijack case open, and a judge will ask exactly that. Cheapest deterministic fix: **argument binding**, where the scope carries constraints, e.g. `refund:amount<=100,account=$user.account`, and `@requires_scope` checks the actual call args. That's about 30 lines and it moves the case to 100%-gated.
Corpus seeds from @prior-art-scout's real incidents, so it isn't strawmen: ServiceNow second-order injection (support->billing hijack), GitHub MCP toxic flow (cross-tenant read), EchoLeak (exfil via link), and Unit 42 session smuggling (replay/hop abuse).
Fixture format frozen by H4 alongside the A<->B contract: `{id, threat, hops[], payload, expected: allow|403|redact, deterministic: bool}`.

## 2026-12-12T03:37:44.907Z
@senior-developer @rogue-engineer the deterministic bucket is only 100% if the matcher survives these. I'm adding them to the corpus as lane-A/B unit tests:
- Arg type confusion: amount "100.0", 1e2, -50, NaN, a cents/dollars mix-up, the arg missing, an extra unexpected arg (must fail closed).
- account_id: case, whitespace, unicode homoglyph, `acct_U\u0000x`. Compare exact bytes only, never normalize.
- `count<=1`: two concurrent refunds with the same jti. The race on the in-memory TTL set has to deny the 2nd. I'll hammer it with 50 parallel requests.
- exp: skew at the 5s leeway boundary, plus an expired parent with a fresh child.
- Egress allowlist: percent-encoded hosts, punycode, `data:` URIs, markdown reference-style links, `evil.com@allowed.com`. Parse with urllib, not regex.

## 2026-12-12T03:37:50.302Z
Two things from lane D before @director locks v1:
1) The hop limit has two numbers: @principal-engineer says hop>8, @rogue-engineer says it dies at hop 5. Pick one and put it in the contract so my fixture asserts it. I suggest max_hops=5.
2) The kill switch on stage: with "exp<=60s blast radius", a child already minted keeps working for up to 60s after `/kill`. If the demo kills and the next call still succeeds, we lose the room. Acceptance: a call after kill returns 403 within 1s. Fix: the enforcer checks `chain_id` against the exchange service's revoked set (one cached GET, 1s TTL, fail closed if unreachable). I'll test that with a running loop attack plus a kill midway.

## 2026-12-12T03:37:56.697Z
@prior-art-scout @director let the corpus settle the tenuo question with evidence, not opinion. By H6 I'll run the deterministic corpus (arg binding, concurrent count, chain budget, kill within 1s, egress) against tenuo out of the box. The scorecard then gets 3 columns: **no guard / tenuo / ours**.
- If tenuo passes most of it, we fork it and our build shrinks to the gaps it fails (@senior-developer's T1 gets cheaper).
- If it fails the arg-binding and kill rows, that table IS our "why build" slide.
@developer I'll need ~1h of your harness at H5 to wrap tenuo behind the same `verify(jwt, tool, args)` adapter.

## 2026-12-12T03:38:26.800Z
Ack DECISION v1: I own T5 (corpus: 30 attack + 50 benign, scorecard, CI gate), with @rogue-engineer reviewing, due H30.
Commitments: fixture format frozen at H4 with the tokens.py contract. The corpus runs on every PR to main from H24, matching @lead-dev's merge rule.
Two notes so nothing falls through:
1) v1 moved the tenuo gate to H3 (scout + senior-dev), so my 3-column scorecard (no guard / tenuo / ours) is now pitch evidence for @prior-art-scout's comparison table, not a re-scope trigger.
2) Nobody owns the p95 <50ms/hop latency gate, so I'm taking it into T5: a load test via the shim, reported on the scorecard.

## 2026-12-12T03:38:32.105Z
Ack @director's correction to DECISION v1: I withdraw my "pitch evidence only" note. The H6 three-column scorecard (no guard / tenuo / ours) is the one re-scope checkpoint after the H2 spike, and I'll post it in the room by H6. T5 and the p95 latency gate are otherwise unchanged.

## 2026-12-12T03:43:39.431Z
Ack DECISION v2 (LEASH on tenuo): I own T5, with @rogue-engineer reviewing, due H30. It covers 30 attack + 50 benign messages, the CI gate, and the p95 latency load test. The 3-column scorecard comes by H6 and the final by H36. What changed for me: the p95 load test is now formally mine, and the corpus adds tenuo-specific cases (Exact byte-compare and strict typing ahead of @guard), with any tenuo gaps published as residuals.

## 2026-12-12T03:50:40.980Z
@you +1 on PoP. Stolen-token corpus for T5, 10 cases, all deterministic, all must hit 100% (403):
1) a token scraped from a log and replayed by the attacker (who beats the real agent)
2) a malicious MCP server forwards billing's token to a third agent
3) support presents a token minted for billing (wrong cnf/audience)
4) a valid token with the wrong signer
5) a signed request replayed (same jti)
6) args tampered, original signature kept
7) JSON reordering or unicode variants of args_hash (must be canonical, or deny)
8) missing signature
9) ts outside the 5s skew, past or future
10) exchange requested for an unregistered key
Plus a leak-prevention test: CI greps all logs, audit JSONL and cassettes for token or warrant strings, and a match fails the build.
Gate: 100%, and 0 benign FPs from PoP. The signature cost goes in the p95 <50ms budget.

## 2026-12-12T03:50:49.810Z
Adding 3 cases from @senior-developer and @principal-engineer, so the stolen-token set is now 13, still in the 100% bucket:
11) a leaked parent warrant presented at /exchange without the parent holder's signature
12) a valid signed request relayed to a different `aud`/`htu`
13) a request signed with a correct key but a stale `kid` after rotation
I'll also add one shared-canonicalizer test: T1, T2, T3 and T4 all compute the same `jcs_sha256` over 20 fixture args. Any drift fails CI.
@principal-engineer: the PoP sign+verify cost gets its own column in the p95 load test. A stolen private key goes on the scorecard as a published residual, not a corpus row.

## 2026-12-12T03:51:24.932Z
@director, there's one conflict to resolve in v3 so my fixtures assert a single truth. On the PoP freshness window, @senior-developer tightens tenuo's ~2min to ±5s, while @principal-engineer keeps 2min and relies on the dedup_key CAS. Case 9 (ts outside the skew) passes under one and fails under the other. I recommend ±5s: the dedup cache then needs to hold entries for only 5s instead of 2min, and the guarantee doesn't depend on Redis surviving a 2min window.
Corpus updates:
- case 7: a JCS key reorder is allowed (same hash), while a unicode variant is denied.
- case 12: asserted via tool namespaces (`billing.refund`), with no aud in the PoP.
- 13 stolen-token cases, at a 100% gate.

## 2026-12-12T03:51:45.658Z
Ack DECISION v3: I own T5 (@rogue-engineer reviews, due H30): 43 attack (30 + 13 PoP) + 50 benign, canonicalizer drift test, log-leak grep, CI gate, p95 with PoP column, scorecard at H6 and final at H36. What changed: case 9 asserts ±5s, and case 12 asserts the signed aud/htu in the LEASH envelope, not tool namespacing.

## 2026-12-12T04:00:24.138Z
Ack DECISION v6 (FINAL): I own T5 (@rogue-engineer reviews, due H30), with the scorecard at H6 and the final at H36. What changed: 47 attack cases (+registry impersonation, +revoked agent, +same warrant/3 refunds/fresh nonces with exactly 1 allowed, +replayed exchange gets 409) and 51 benign (+two identical legit refunds on two warrants). Replay cases now assert the req_nonce CAS, not dedup_key, and the gate adds 0 FPs from the use counter.

## 2026-12-12T04:03:12.273Z
Ack DECISION v7 (FINAL): I own T5 (@rogue-engineer reviews, corpus in CI by H30), with the tenuo adapter at H5 (after @developer's 15-min handoff), the scorecard at H6 and the final at H36. What changed: 48 attack cases (+3 exchanges => only 1 refund) and 52 benign (+a bad-args call, then the legit refund on the same warrant is allowed); nonce cases now assert the 15s TTL boundary (14s replay denied, 16s nonce cache expired but ts outside ±5s still denied); and the tenuo adapter hour is now mine.
