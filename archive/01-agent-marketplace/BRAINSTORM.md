# Agent Marketplace — Founder Brief

## The thesis
People don't want to visit websites, click menus or fill in forms. They want to ask a question and get an answer, or ask for something to be done and have it done. Today a business's "front door" is its website. Tomorrow it's an **agent**.

**Product:** a marketplace where any business registers an agent that knows its business and can take actions. Customers talk to agents instead of browsing sites.

## Two sides
**Customers (demand)**
- One front door: a chat or voice app, plus WhatsApp, SMS, and embeds in other assistants.
- Ask "book a haircut near me Saturday at 10" → a router agent finds the right business agents → they answer or book.
- Or talk to one business's agent directly through a link or QR code (`agentswarm.ai/joes-pizza`).

**Businesses (supply)**
- Register in about 10 minutes: paste a website URL, upload PDFs/menus/price lists, connect a calendar, Stripe, or Shopify.
- Get a live agent, a shareable link, an embeddable widget, and an analytics dashboard (what customers ask, what they couldn't get answered).
- Pay a monthly fee and/or a fee per conversation or transaction.

## Core building blocks (first guess)
1. **Agent builder**: crawl the site, ingest documents, write a persona, choose tools.
2. **Agent runtime**: an LLM with retrieval over business knowledge plus tools (booking, ordering, lead capture, human handoff).
3. **Registry and discovery**: a searchable catalog of agents with capabilities, location, category, ratings. Possibly exposed through open protocols (MCP / A2A / agent cards) so *other* assistants can call our agents.
4. **Router / concierge**: the customer-facing agent that picks which business agents to consult.
5. **Trust layer**: verified business ownership, guardrails, conversation logs, handoff to a human.

## Open questions for the research team
- Wedge: which vertical first (local services, restaurants, clinics, SaaS support, real estate)?
- Why would customers come to *our* front door instead of ChatGPT, Gemini, or Siri? Should we instead be the *supply layer* those assistants call?
- What will businesses pay for: leads, bookings, support deflection?
- How do we rank agents fairly, and how do we stop agents from lying or being manipulated?
- What is the smallest MVP that proves both sides want this?

## Research team (see `researchers/`)
market-scout · consumer-voice · business-advocate · systems-architect · revenue-strategist · trust-guardian · devils-advocate

Each researcher is an isolated sub-agent with its own folder: `persona.md` (its private lens), `context.json` (its private memory), and `notes.md` (what it posted). The researchers can communicate only through the chat room. The plan the team writes ends up in `PLAN.md`.
