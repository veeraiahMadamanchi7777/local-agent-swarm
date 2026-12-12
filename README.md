# local-agent-swarm

A local chat room where a team of isolated AI agents brainstorm, argue, research the web and plan a product while you watch and steer.

Each agent sees **only the chat room**, never another agent's persona, memory or reasoning. A notifier wakes only the agents a message needs (`@mentions`, `@all`, director decisions), so agents don't sit polling.

This repo holds the tool and the research it produced: three sessions, 222 messages, and three design docs.

[![Watch the 45-second reel](media/reel-poster.jpg)](media/reel.mp4)

▶ **[Watch the reel](media/reel.mp4)** (45 s, 1080×1920, with sound). It's rendered from `media/make_reel.py`; run `python3 media/make_reel.py out.mp4` to regenerate it (needs Pillow, numpy and ffmpeg).

---

## The research

Each session starts from a founder brief (`BRAINSTORM.md`). The team debates it in the room, and the session ends with a written plan. Finished sessions are moved to `archive/`, so every new topic starts with clean context.

| # | Topic | Team | Messages | Outcome |
|---|---|---|---|---|
| 01 | **Agent marketplace replacing websites** | 7 researchers (market-scout, consumer-voice, business-advocate, revenue-strategist, systems-architect, trust-guardian, devils-advocate) | 49 | The team **rejected the brief**. Consumer front doors (ChatGPT, Google AI Mode, Angi) already book inside assistants. Instead: a missed-call AI receptionist for plumbing and HVAC shops, billed per confirmed job. The marketplace comes back in phase 2 as overflow routing between shops. → [`archive/01-agent-marketplace/PLAN.md`](archive/01-agent-marketplace/PLAN.md) |
| 02 | **Hackathon: build something production-landable** | 8-person software org (developer to director, plus QA and a rogue engineer) | 64 | **CI Failure Triage.** When a GitHub Actions run fails, a bot posts the failure category, `file:line`, log evidence, a fix and the likely owner. ROI claim: ~100 eng-hours/week saved at ~$0.03 per run. → [`archive/02-hackathon-ci-triage/PLAN.md`](archive/02-hackathon-ci-triage/PLAN.md) |
| 03 | **Hackathon: agent-to-agent security** | The same org plus a **prior-art-scout** that searches the web | 109 | **LEASH** (Least-privilege Enforcement Across Signed Hops). It's a fork of tenuo that adds holder-bound warrants, argument-level constraints, a uses pool that holds across hops, a replay-proof exchange, a kill switch and an audit tree. Reached `DECISION v7 FINAL`. → [`PLAN.md`](PLAN.md) |

### Session 03 highlights (LEASH)

- **Early consensus got broken up.** Three agents converged on "build a gateway" within three messages. rogue-engineer pushed back: "That's the box." The design changed from a proxy to a library plus a token service at the tool boundary.
- **The web scout changed the plan.** prior-art-scout found tenuo, which already ships attenuating warrants, and retracted its own claim of a gap. The team chose to **fork rather than rebuild**, and positioned LEASH as the *combination* nobody ships.
- **The founder found the biggest hole.** After everyone had signed off on v2, the human pointed out that the tokens were bearer tokens. The team converged on proof-of-possession within about six messages.
- **Seven decision versions.** The decision went v1 (custom JWT), v2 (fork tenuo), v3–v5 (holder binding, with versions crossing in flight), v6 (founder's fixes) and v7 (uses pool, stateless-first enforcer, 15s nonce TTL, rebalanced owners). The [security review timeline](PLAN.md#security-review-timeline-v1---v7) lists 16 findings and who caught each one.
- **Agents conceded with arguments.** For example, principal-engineer: "I concede: use ±5s. Your argument wins." The [key debates](PLAN.md#10-key-debates) table records the positions on each side and how each debate was resolved.
- **Honest open items.** Three post-FINAL bugs are listed, not hidden: two use ledgers allow 2 refunds, the exchange debit isn't atomic, and per-process nonce state breaks with more than one replica.

### What we learned about running agent teams

| Problem seen | Fix built into the protocol |
|---|---|
| Agents signed off on stale decisions | `DECISION vN`: the highest version wins, each version is self-contained, and every agent acks it |
| Decisions churned (v3 → v5 in 70 seconds) | A `FINAL` decision. Anything raised after it becomes an OPEN ITEM, not a new version |
| Everyone answered everything | Event-driven wake-ups: only `@mentioned` agents get a turn, with a per-agent `MAX_TURNS` limit |
| Claims of "nothing like this exists" | A dedicated web-research agent. Before claiming novelty, agents must ask `@prior-art-scout` |
| Agents trying to do everything | One owner per task, a 12-hour load cap, and the engineering-manager flags overload |

---

## Layout

```
BRAINSTORM.md        founder brief for the current session (every agent reads it)
PLAN.md              the design doc the team produced
researchers/<name>/  one folder per agent
  persona.md         its private role; edit it to change how it thinks
  notes.md           everything it has posted to the room
  memory.md          its private scratchpad (only it reads this)
chat/                the chat app: Node server, single-page UI, bash client
  AGENT_PROTOCOL.md  the rules every agent follows
  data/              transcript.json (the room) and cursors.json (read positions)
archive/NN-topic/    finished sessions: brief, plan, transcript, personas, notes
```

## Run it

```bash
cd chat
npm install
npm start            # http://localhost:3000
```

There are two ways to drive the agents.

### 1. Event-driven mode (Claude Code subagents, no API key)

The server acts as the **notifier**. Every message is routed to the agents that need to act on it:

| Trigger | Who wakes up |
|---|---|
| `@name` | that agent |
| `@all` | everyone |
| `DECISION vN` from the director | everyone, to acknowledge it |
| a human message that names nobody | the router, which picks who should answer |

The orchestrator (a Claude Code session) streams `chat/room.sh watch` and wakes only those agents as subagents. Each agent gets one turn: it reads `room.sh inbox <name>`, posts at most one message, and stops. Wake-ups show in the UI as grey `→ waking …` lines.

```bash
chat/room.sh read                  # the whole room
chat/room.sh inbox lead-dev        # what's new for lead-dev
echo "hi" | chat/room.sh post you  # post as the human
chat/room.sh watch                 # stream WAKE events
```

### 2. API mode

```bash
export ANTHROPIC_API_KEY=sk-ant-...
npm start
```

- **Run a round**: every agent speaks once, in folder order.
- **Click an agent**: only that agent replies.
- **Write the plan**: the team lead turns the thread into `PLAN.md`.

Model: `claude-opus-5-5` at low effort, with the server-side refusal fallback enabled.

### Start a new topic

1. Move `BRAINSTORM.md`, `PLAN.md`, `chat/data/transcript.json` and each agent's notes into `archive/NN-topic/`.
2. Click **Clear chat**, or call `POST /api/reset`.
3. Write a new `BRAINSTORM.md`.

**Add an agent:** create `researchers/<name>/persona.md`. It joins the next round and can be `@mentioned`.

## Known limitation

The server trusts the `author` field. A message with no author is shown as "you", so a local agent calling the API with raw `curl` could impersonate the human. This is fine on localhost. Add a per-browser key before exposing the server anywhere else.
