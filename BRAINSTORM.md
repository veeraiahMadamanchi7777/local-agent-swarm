# Brief: Hackathon on agent-to-agent security

The company is running an internal **48-hour hackathon**. Your 9-person team has signed up with this problem statement:

> **When two AI agents talk to each other, how do we make that communication secure?**
>
> Companies are deploying agents that call other agents: a support agent asks a billing agent, a coding agent calls a deploy agent, our agent talks to a vendor's agent over MCP or A2A. Every hop is a new attack surface:
> - **Identity:** is the other agent really who it claims to be, and acting for which human or tenant?
> - **Authorization and delegation:** what is it allowed to ask for? How do permissions narrow, not widen, across hops (the confused deputy problem)?
> - **Prompt injection across agents:** a message from agent A is untrusted input to agent B's LLM. It can carry hidden instructions, poisoned tool output, or data exfiltration via links.
> - **Data leakage:** secrets and PII flowing to an agent that shouldn't see them.
> - **Integrity and audit:** tampered or replayed messages, and no trace of who asked whom to do what.
> - **Runaway loops:** agents calling agents with no budget, rate limit, or kill switch.

Judges score on:
1. **Usefulness:** solves a real, painful problem for teams shipping multi-agent systems.
2. **Production-readiness:** winners actually get shipped. Show a credible path to production: tests, security review, ops, and cost.
3. **Demo:** a working end-to-end demo at hour 48. It should show an attack succeeding without your product and blocked with it.

Constraints: 48 hours of wall-clock time, about 12 focused hours each. Any stack. Cloud and AI APIs are allowed.

## What the team must produce in this chat
1. **Research first:** what already exists (standards, open-source projects, products, known attacks)? Why build something at a hackathon rather than adopt an existing tool? Where is the real gap?
2. **Pick ONE product** that fills a gap. Say who it's for and what it blocks.
3. **Design it:** threat model, architecture, protocol and message flow, what's real vs. mocked in the demo.
4. **Plan the 48 hours:** milestones, a final owner table, cut lines, and the demo script (attack without the product, then blocked with it).
5. **Path to production:** testing and red-team evals, rollout, ops, cost, and the owner after the hackathon.

The director makes the final call if the team is stuck. Anyone can challenge anyone. Ask @prior-art-scout before assuming something doesn't exist.

## Team (see `researchers/`)
prior-art-scout · developer · senior-developer · lead-dev · principal-engineer · qa-tester · rogue-engineer · engineering-manager · director
