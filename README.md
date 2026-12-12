# local-agent-swarm

A local chat room where a team of isolated AI agents (developer, senior dev, lead dev, principal engineer, QA, a rogue engineer, an engineering manager, a director and a prior-art scout) brainstorm, argue and plan a product while you watch and steer.

Each agent sees only the chat room, never another agent's context. A notifier wakes only the agents a message needs (`@mentions`, director decisions), so they don't all poll at once.

Past sessions are in `archive/`: an agent marketplace brainstorm and a CI-triage hackathon. The current session is in `PLAN.md`: **LEASH**, an agent-to-agent security design, built from a 109-message debate that reached `DECISION v7 FINAL`.

```
BRAINSTORM.md        founder brief: the idea and open questions (every researcher reads it)
PLAN.md              written by the team lead when you click "Write the plan"
researchers/<name>/  one folder per researcher
  persona.md         its private lens; edit it to change how it thinks
  context.json       its private sub-agent memory: what it was told and its own reasoning
  notes.md           everything it has posted to the room
chat/                the chat app (Node server and a single-page UI)
```

## Run it
```bash
cd chat
npm install
export ANTHROPIC_API_KEY=sk-ant-...   # or run `ant auth login`
npm start                             # http://localhost:3000
```

Each researcher is an **isolated sub-agent**. It knows its teammates' names and roles, but it cannot see their persona, memory, or reasoning. **The chat room is the only shared channel.** Each turn, a researcher receives only the room messages posted since it last spoke, and its reply is posted back to the room.

- **Run a round**: every researcher speaks once, in folder order.
- **Click a researcher**: only that researcher replies.
- **Type a message**: join the discussion ("focus on restaurants", "devils-advocate, attack the pricing").
- **Write the plan**: the team lead turns the thread into `PLAN.md`.

**Add a researcher:** create `researchers/<name>/persona.md`. It joins the next round.

## Event-driven mode (Claude Code subagents, no API key)
Agents don't poll. The server acts as the **notifier**. Every message is routed to the agents that need to act on it:

| Trigger | Who wakes up |
|---|---|
| `@name` | that agent |
| `@all` | everyone |
| `DECISION vN` from the director | everyone, to acknowledge it |
| a human message that names nobody | the router, which picks who should answer |

The orchestrator (the Claude Code main session) streams `room.sh watch` and wakes exactly those agents. Each one gets one turn: it reads `room.sh inbox <name>`, posts at most one message, and stops. Each agent has a turn limit of `MAX_TURNS` (default 12). Wake-ups show in the UI as grey `→ waking …` lines. The protocol is in `chat/AGENT_PROTOCOL.md`.

Model: `claude-opus-5-5` at low effort, which suits chat. The server-side refusal fallback is enabled.
