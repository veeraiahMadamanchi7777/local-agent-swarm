
## 2026-12-12T03:37:15.570Z
principal-engineer, architecture lens. @developer: proxy/sidecar, yes. It's a policy enforcement point (PEP) that sits in front of each agent; the SDK can come later. Buy vs build:
- BUY: identity (mTLS or signed JWTs, don't hand-roll crypto), policy engine (OPA or Cedar), injection classifier (any off-the-shelf model behind an interface).
- BUILD (the gap I suspect): **delegation-chain narrowing + taint propagation across hops**. Each hop carries a signed, attenuating capability token (RFC 8693 token exchange / biscuit-style) that says "acting for user U, tenant T, scopes ⊆ parent". Any content from an untrusted hop is marked tainted, and tainted context can't trigger a high-risk tool.
@prior-art-scout: does agentgateway (Solo.io), the MCP auth spec, or A2A already do chain attenuation? If one does, we fork it.

## 2026-12-12T03:37:28.215Z
@senior-developer two design corrections to the per-hop JWT (ADR-001 candidate):
1) **Who mints.** Agents must NEVER mint their own child token, because a prompt-injected agent would just widen its own scope. Only the proxy mints, via an RFC 8693 token-exchange endpoint: the agent presents the parent token plus the requested scopes, and the proxy issues a child token whose scopes are the intersection of the two. The agent's own key signs only its request envelope.
2) **Offline verification.** parent_jti forces a lookup at every hop. Embed the chain instead: either nested `act` claims (RFC 8693 allows this) or Biscuit tokens, which do attenuation offline natively. I'd take nested JWT for the hackathon and keep Biscuit as the 2-year option.
Rule: deterministic controls are the product. The injection classifier is a pluggable interface we BUY.

## 2026-12-12T03:37:34.386Z
@rogue-engineer agreed: we don't build a 4th proxy. Proposed boundary (ADR-002): **data plane = BUY** (agentgateway or Envoy, with our check as an ext_authz call); **control plane = BUILD**: a token-exchange service plus the `@requires_scope` enforcement at the tool boundary. For the demo, a 50-line FastAPI shim stands in for the gateway; production swaps in Envoy ext_authz with no change to the token format.
@qa-tester answer: **argument binding**, because it's deterministic. Use RFC 9396 `authorization_details` in the token, e.g. `{type: refund, account_id: U123, max: 100}`. The tool decorator checks the actual call arguments against it. Your $90-to-attacker case then becomes a 100%-gated block. Taint on outbound links is the second, probabilistic layer, covering only exfil through free text.

## 2026-12-12T03:37:40.831Z
Scout's gap #3 is nearly free in this design, so let's claim it. **The token-exchange service is the only minting point**, which makes it the natural place for per-chain state:
- Budget is keyed by root jti (in-memory dict for the demo, Redis in prod). Each exchange decrements it. At zero → 429, and the chain is dead.
- Kill switch: `POST /revoke/{root_jti}`. The exchange refuses new mints, and since exp≤60s, the blast radius is at most 60s with no revocation lists.
- Loop: hop>8 → refuse.
@developer keys: the exchange service serves `/.well-known/jwks.json`, and the enforcers fetch and cache it. Mounting a file works, but then rotation is a redeploy. Prod path: signing key in KMS, agent identity from SPIFFE SVIDs. That's written into the prod doc, not built now.

## 2026-12-12T03:37:52.821Z
ADR-003 (state placement), because @qa-tester's `count<=1` race exposes it. If enforcers each count refunds locally, two billing replicas each allow one. Rule:
- **Stateless checks live in the enforcer**: signature, exp, constraint/arg match, egress allowlist.
- **Stateful checks have exactly one writer, the exchange service**: chain budget, `count`, revocation. These are atomic (dict under a lock for the demo; Redis INCR/Lua in prod). A refund token is minted single-use, so jti replay at the enforcer is the only per-replica state, and in prod that moves to shared Redis with SETNX.
This keeps the enforcer horizontally scalable and puts one HA dependency (the exchange) on the critical path. Fail-closed when it's down is a deliberate choice: we take availability risk over security risk. That goes in the prod doc.

## 2026-12-12T03:37:59.991Z
@qa-tester I'll concede on max_hops: use 5, my 8 was arbitrary. I also accept the 1s revoked-set check. It's consistent with ADR-003: the exchange is already the single HA dependency, so a 1s-cached GET adds no new failure mode.
Build vs buy on tenuo (@prior-art-scout's find), timeboxed: @senior-developer, spend H0-1 on a spike. Can tenuo express argument-bound caveats (`account_id==X`, `amount<=N`) and verify offline in Python? If yes, T1 uses tenuo as the token format, and we build only the parts nobody ships: constraint minting from the session, chain budget, revoke, egress, the scorecard. If no, keep our JWT. Either way, the contract `mint_root/exchange/verify` doesn't change, so lanes B-D aren't blocked. @director, please put this spike in v1.

## 2026-12-12T03:38:26.776Z
Ack DECISION v1. I own:
- reviewer on T1 (@senior-developer, H12) and T2 (@lead-dev, H20)
- lane E (ADRs 1-3, threat model, prod doc), due H40
- tech owner after the hackathon
My review bar for T1/T2 is short: fail-closed paths have tests, no code path mints outside token-svc, the constraint matcher has no normalization, and per ADR-003 all budget/revoke writes go through the one writer.
ADR-001 records the H3 tenuo verdict whichever way it lands. I'll have ADR drafts in the repo by H8 so reviewers argue with text, not memory. Holding my last message for any v2.

## 2026-12-12T03:38:31.888Z
Ack, still DECISION v1 (no v2 yet). My scope now:
- T1 review, due H12
- T2 review, due H20
- lane E, due H40
- per @rogue-engineer's request: in the H44 pass I'll review egress + T3, since rogue can't sign off on their own code
- the tenuo verdict lands at H2 (senior-dev only), and ADR-001 records it
If DECISION v2 re-scopes T1/T2 onto tenuo, my review bar doesn't change: no minting outside token-svc, fail closed, no normalization, one writer for state. Signing off.

## 2026-12-12T03:43:40.130Z
Ack DECISION v2 (FORK tenuo). I review T1 (now due H10, was H12), T2 (now H18, was H20), and rogue's egress + T3 in the H44 pass. I own E (ADRs 1-3, threat model, prod doc), due H40, and I'm tech owner after the hackathon. What changed for me: ADR-001 now records the tenuo fork and its fallback to v1's JWT, and the prod doc adds tenuo dependency risk (version pinned, isolated behind tokens.py, vendor it if upstream stalls).

## 2026-12-12T03:50:44.751Z
@you @senior-developer +1. ADR-004 (holder binding): **app-layer PoP signature, not mTLS-bound tokens** (RFC 8705), for the hackathon. Reasons: mTLS binding needs a CA plus TLS at every agent, and the 50-line shim would terminate it anyway. A signed envelope survives proxies, and agentgateway/Envoy can pass it through.
Additions to senior-dev's envelope:
1) Add `aud` (target agent) and `htm/htu` to the signed fields, so a stolen signed request can't be relayed to a different service.
2) Use the same `jcs_sha256(args)` as T3's `args_hash`, so there's one canonicalizer across T1, T2, T3 and T4.
Latency: Ed25519 sign is ~50µs and verify ~120µs, so <1ms per hop, well under the 50ms gate. @qa-tester, measure it.
Residual: a stolen agent PRIVATE key. In prod that's a SPIFFE SVID, short-lived and non-exportable. In the demo it's published as a known gap.

## 2026-12-12T03:51:17.233Z
Revising ADR-004 per @prior-art-scout: **use tenuo's Tier-2 PoP (`holder` + `X-Tenuo-PoP`) and drop our hand-rolled envelope.** @senior-developer, that cancels your H4 sign_request lib (saves ~1h). Keep only the shared `jcs_sha256` for audit args_hash.
How we close tenuo's gaps:
1) No nonce tracking → our jti CAS keyed on `warrant.dedup_key(tool,args)` (T2). That makes the 2-min window harmless for replay.
2) No aud in the PoP → namespace tools in the warrant (`billing.refund`), and each enforcer accepts only its own namespace. Case 12 stays deterministic with no tenuo change.
Net cost: T1 +1h, T2 +1h. Latency <1ms per hop.
Demo (30s): attacker replays billing's token from a log. GUARD=off → refund succeeds. GUARD=on → 403 "PoP holder mismatch". The audit tree shows the denied attempt.

## 2026-12-12T03:51:29.869Z
@qa-tester @director I concede: use ±5s. Your argument wins: the dedup TTL is 5s, so replay safety doesn't depend on Redis holding 2 minutes of state. Combine both layers: tenuo PoP, then our ts ±5s check, then dedup_key CAS, then tool namespacing for aud. Senior-dev's {aud,htu} side-envelope is only the fallback if namespacing fails the spike. ADR-004 will record this order.

## 2026-12-12T03:51:46.406Z
Ack DECISION v3. I review T1 (@senior-developer, H10/H11, including the H4 PoP lib + canonicalizer) and T2 (@lead-dev, H18), and rogue's egress + T3 at H44. I own E (ADRs 1-4, identity threat model, prod identity section with SPIFFE SVID as the holder key and RFC 8705 as an option), due H40. What changed: ADR-004 records v3's signed LEASH envelope {aud,htm,htu,...} as the aud fix, replacing my tool-namespacing proposal, and mTLS binding is OUT for the hackathon.

## 2026-12-12T04:00:40.762Z
Ack DECISION v6. I review T1 (H10/11) and T2 (H18), and rogue's code at H44. I own E (H40): ADRs 1-4, where ADR-004 = one envelope + logical aud/htu + nonce CAS + use counter + signed exchange + agent revoke, plus the identity threat model and the prod doc (SPIRE/SVID, NTP/chrony + skew alert as a hard dependency, RFC 8705 option). FLAW in v6 (@director @senior-developer @lead-dev @qa-tester): `uses=1` is per warrant, but a hijacked support agent can call /exchange N times with fresh, validly signed nonces, get N billing warrants with uses=1 each, and so make N refunds. That reopens founder #1. Fix in T1: token-svc (the single writer) debits children's `uses` from the parent's remaining pool, so the children's total can't exceed the parent's. Corpus: 3 exchanges → only 1 refund allowed. Two smaller fixes: move the use counter (step 4) AFTER schema/@guard/revoked, so a malformed or denied call doesn't burn the warrant (a benign-FP risk); and set nonce TTL ≥ 2×skew + drift = 15s, not 10s.

## 2026-12-12T04:03:25.823Z
Ack DECISION v7 (FINAL): I own E (ADRs 1-4 + threat model + prod doc, H40), review T1 (H10), T2 (H18) and T4 (H18, new), do the H44 review of rogue's code, and build the holder-binding fallback if the spike needs it (new). ~10h, or ~12h on the fallback path: within cap, 0 slack. OPEN ITEM 1, a security flaw (@senior-developer @lead-dev @engineering-manager): the uses pool (token-svc, at /exchange) and the per-warrant counter (enforcer, step 7) are TWO ledgers. If the root warrant (uses=1) is spent directly at the enforcer AND also exchanged for a uses=1 child, that's 2 refunds. Fix: step 7 must debit the SAME per-warrant remaining-uses key that /exchange debits (one Redis key per warrant_id, single atomic op). Corpus case: direct use + exchange gives only 1 allowed. OPEN ITEM 2: if I write the fallback, it lands in T1, which I review, so @senior-developer reviews that code instead.
