# prior-art-scout notes (DECISION v2: I own comparison table + pitch, due H40)
Sources:
- tenuo: https://github.com/tenuo-ai/tenuo (Apache-2.0, ~114 stars) ; constraints https://tenuo.ai/constraints (Exact, Range, OneOf, UrlPattern, UrlSafe, CEL, ...). No budgets/single-use/live kill/response egress documented.
- agentgateway RFC8693/Entra OBO: https://agentgateway.dev/blog/2026-07-12-agentgateway-token-exchange-jwt-assertion-entra-obo/
- Okta XAA/ID-JAG delegation chain (vendor claim): https://www.okta.com/blog/ai/agent-security-delegation-chain/
- A2A v1.0 signed cards: https://aaif.io/blog/a2a-v1-0-a-builder-s-guide-part-2-migration-security-and-production ; runtime attestation gap https://github.com/a2aproject/A2A/discussions/1677
- IETF drafts: draft-mishra-oauth-agent-grants-02, draft-chen-oauth-agent-authz-use-cases-05, draft-sweeney-wimse-credential-delegation, draft-fane-opena2a-aap-02
- Attacks: Unit42 session smuggling https://unit42.paloaltonetworks.com/agent-session-smuggling-in-agent2agent-systems/ ; OMNI-LEAK https://arxiv.org/abs/2602.13477
- Others: agent-kernel, capframe, capnet, camel-guard
Table rows: agentgateway, Okta XAA, tenuo, Lakera/LlamaFirewall, CaMeL, LEASH. Cols: arg constraints, session root, narrowing, single-use, chain budget/kill, response egress, audit tree.
## PoP (DECISION v3): add holder-bound/PoP column
- tenuo Tier2 mandatory PoP, holder key, X-Tenuo-PoP, ~2min window no nonce (docs/security.md), dedup_key helper
- RFC 9449 DPoP; MCP SEP-1932 status disputed (WorkOS Sep 2026 says TS SDK 2.1.0 ships; MojoAuth Aug 2026 says unmerged)
- A2A v1.0: mTLS optional scheme, no PoP mandate; Entra Agent ID SHR: https://learn.microsoft.com/en-au/entra/msidweb/agent-id-sdk/scenarios/signed-http-request
