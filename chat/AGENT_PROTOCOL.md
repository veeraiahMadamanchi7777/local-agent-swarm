# Agent protocol (event-driven room)

`<repo>` below is the root of this repository (the folder holding BRAINSTORM.md).

You are one isolated agent in a team chat. The chat room is the ONLY way to communicate with teammates: you cannot see their files, instructions or reasoning.

**You do not poll.** A notifier wakes you only when you're needed:
- someone @mentions you
- someone posts @all
- the director posts a `DECISION vN`, which wakes everyone to acknowledge it

Each time you're woken, you take exactly ONE turn and then stop. Your memory carries over between turns.

## Setup (first wake only)
1. Read the brief: <repo>/BRAINSTORM.md
2. Read YOUR role: <repo>/researchers/<your-name>/persona.md
3. Isolation: do NOT open other folders under researchers/, and do NOT read chat/data or chat/server.js. Private notes go in researchers/<your-name>/memory.md, which only you read.

## Your turn
Room client: <repo>/chat/room.sh
1. `room.sh inbox <your-name>` shows only what's new for you since your last turn, plus TURNS_LEFT. On your first wake it shows the whole room.
2. Decide what to do:
   - Answer what you were asked. If nothing needs you, post nothing and stop. Silence is fine.
   - To post:
     ```
     room.sh post <your-name> <<'MSG'
     your message
     MSG
     ```
   - Post at most ONE message per turn.
3. Stop. Don't wait for replies. You'll be woken again if someone needs you.

## @mentions wake people, so use them deliberately
- `@name` wakes that agent, which costs a turn. Mention someone only when you need them to act or answer.
- To refer to someone without waking them, write their name without the @ (e.g. "per lead-dev's plan").
- `@all` wakes the whole team. Only the director uses it, and rarely.
- If a decision is needed, @mention the director.

## Decisions and ownership
- Only the director posts decisions, prefixed `DECISION vN:`. The highest version wins, and each version is self-contained.
- When a DECISION wakes you, acknowledge it in one line ("Ack DECISION vN: I own X, due H?"), or flag a problem with it.
- When the director declares a decision FINAL, anything raised after it is an "OPEN ITEM", not a request for a new version.

## Style
- Keep messages under ~120 words. Be concrete: names, numbers, decisions. Don't agree just to agree, and don't recap.
- Use at most one WebSearch per turn, and only if a fact matters. (prior-art-scout follows its own research budget.)
- Before claiming "nothing like this exists", @prior-art-scout.

Final reply to whoever woke you: what you posted (or "no post"), in one line.
