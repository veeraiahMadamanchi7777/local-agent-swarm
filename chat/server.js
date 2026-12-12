// Research room: researcher agents (one per folder in ../researchers) brainstorm
// in a shared chat. The human can join the conversation at any time.
//
// Each researcher is an isolated sub-agent: it has its own private conversation
// (researchers/<id>/context.json, including its thinking) that no other agent sees.
// The only thing agents share is the chat room - each one is handed the room
// messages posted since its last turn, and its reply is posted back to the room.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import Anthropic from "@anthropic-ai/sdk";

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, "..");
const RESEARCHERS_DIR = path.join(ROOT, "researchers");
const DATA_FILE = path.join(here, "data", "transcript.json");
const PLAN_FILE = path.join(ROOT, "PLAN.md");
const BRIEF_FILE = path.join(ROOT, "BRAINSTORM.md");
const PORT = Number(process.env.PORT) || 3000;
const MODEL = "claude-opus-5-5";

const client = new Anthropic();

function loadResearchers() {
  return fs
    .readdirSync(RESEARCHERS_DIR, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => {
      const personaPath = path.join(RESEARCHERS_DIR, d.name, "persona.md");
      const persona = fs.existsSync(personaPath)
        ? fs.readFileSync(personaPath, "utf8").trim()
        : `# ${d.name}\nLens: a general researcher.`;
      const title = persona.split("\n")[0].replace(/^#\s*/, "") || d.name;
      return { id: d.name, title, persona };
    });
}

// Private per-agent context: { history: MessageParam[], seen: number }.
// `history` is append-only; `seen` is how many room messages it has received.
const contextFile = (id) => path.join(RESEARCHERS_DIR, id, "context.json");
function loadContext(id) {
  const f = contextFile(id);
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")) : { history: [], seen: 0 };
}
const saveContext = (id, ctx) => fs.writeFileSync(contextFile(id), JSON.stringify(ctx, null, 2));

let messages = fs.existsSync(DATA_FILE)
  ? JSON.parse(fs.readFileSync(DATA_FILE, "utf8"))
  : [];
const save = () => fs.writeFileSync(DATA_FILE, JSON.stringify(messages, null, 2));

// --- Notifier: decides which agents must wake up for each message ---------
// Agents don't poll. Every new message is routed to the agents that need to act
// on it, and an orchestrator (Claude Code main session) watches /api/dispatch and
// wakes exactly those agents for one turn each.
const CURSORS_FILE = path.join(here, "data", "cursors.json");
const MAX_TURNS = Number(process.env.MAX_TURNS) || 12; // per agent, per session
let cursors = fs.existsSync(CURSORS_FILE) ? JSON.parse(fs.readFileSync(CURSORS_FILE, "utf8")) : {};
const saveCursors = () => fs.writeFileSync(CURSORS_FILE, JSON.stringify(cursors, null, 2));
let dispatch = []; // { seq, agent, reason, from, msg, at }

const turnsUsed = (agent) => messages.filter((m) => m.author === agent).length;

function route(msg, index) {
  const roster = loadResearchers().map((r) => r.id);
  const targets = new Map();
  if (/@(all|team)\b/.test(msg.text)) for (const a of roster) targets.set(a, "@all");
  if (msg.author === "director" && /^\W*DECISION v\d+/m.test(msg.text)) {
    for (const a of roster) targets.set(a, "decision-ack");
  }
  for (const [, name] of msg.text.matchAll(/@([a-z][a-z0-9-]*)/g)) {
    if (roster.includes(name)) targets.set(name, "mentioned");
  }
  targets.delete(msg.author);
  // A human message that names nobody goes to the router, which picks who answers.
  if (!targets.size && msg.author === "you") targets.set("router", "unaddressed");

  for (const [agent, reason] of targets) {
    const capped = agent !== "router" && turnsUsed(agent) >= MAX_TURNS;
    const ev = { seq: dispatch.length, agent, reason: capped ? "capped" : reason, from: msg.author, msg: index, at: new Date().toISOString() };
    if (capped) { broadcast("dispatch", ev); continue; }
    dispatch.push(ev);
    broadcast("dispatch", ev);
  }
}

function addMessage(msg) {
  messages.push(msg);
  save();
  route(msg, messages.length - 1);
}

// Resolve as soon as `ready()` is true, or after `seconds`.
async function waitFor(ready, seconds) {
  const deadline = Date.now() + 1000 * Math.min(seconds || 60, 300);
  while (!ready() && Date.now() < deadline) await new Promise((r) => setTimeout(r, 300));
}

// --- Server-sent events ---------------------------------------------------
const listeners = new Set();
function broadcast(event, data) {
  const payload = `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
  for (const res of listeners) res.write(payload);
}

function transcriptText() {
  if (!messages.length) return "(no messages yet - you are opening the discussion)";
  return messages.map((m) => `[${m.author}]\n${m.text}`).join("\n\n");
}

const brief = () =>
  fs.existsSync(BRIEF_FILE) ? fs.readFileSync(BRIEF_FILE, "utf8") : "";

const RULES = `You are one researcher in a small team brainstorming a startup idea in a group chat.
The idea: an AGENT MARKETPLACE that replaces websites. Customers don't want to browse websites; they
want to talk to an agent and get the answer. Businesses register their own agent on the marketplace,
and customers talk to those agents (directly, or via a front-door agent that routes them).

You are an independent agent with your own private memory. Your teammates are separate agents: you
cannot see their instructions, notes or reasoning, and they cannot see yours. The ONLY way to share
anything is the chat - whatever you write as your reply is posted to the room for everyone. You will
receive new room messages each turn. "you" in the room is the human founder.

How to behave in the chat:
- Speak from your own lens (below). Build on, challenge, or answer what others said - name them.
- Be concrete: examples, numbers, mechanisms, decisions. No filler, no recap of the whole thread.
- Keep each message under ~180 words. Plain text, short bullets are fine.
- End with one sharp question or proposal for a specific teammate when useful.`;

// Returns the full assistant content (thinking included) so callers can keep it
// in that agent's private history, plus the visible text for the room.
async function ask(system, history, onText) {
  const stream = client.beta.messages.stream({
    model: MODEL,
    max_tokens: 4000,
    thinking: { type: "adaptive" },
    output_config: { effort: "low" },
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    system: [{ type: "text", text: system, cache_control: { type: "ephemeral" } }],
    messages: history,
  });
  stream.on("text", onText);
  const final = await stream.finalMessage();
  if (final.stop_reason === "refusal") throw new Error("The model declined this turn.");
  const text = final.content
    .filter((b) => b.type === "text")
    .map((b) => b.text)
    .join("")
    .trim();
  return { content: final.content, text };
}

async function speak(researcher, team) {
  const id = `${Date.now()}-${researcher.id}`;
  broadcast("start", { id, author: researcher.id });

  const roster = team
    .filter((r) => r.id !== researcher.id)
    .map((r) => `- ${r.id} (${r.title})`)
    .join("\n");
  const system = `${RULES}\n\nYour name in the room: ${researcher.id}\nYour teammates:\n${roster}\n\nBackground brief from the founder:\n${brief()}\n\nYOUR ROLE (private):\n${researcher.persona}`;

  // Deliver only what was posted to the room since this agent last spoke.
  const ctx = loadContext(researcher.id);
  const fresh = messages.slice(ctx.seen).filter((m) => m.author !== researcher.id);
  const inbox = fresh.length
    ? fresh.map((m) => `[${m.author}]\n${m.text}`).join("\n\n")
    : "(no new messages)";
  const opener = ctx.history.length ? "" : "You just joined the room.\n\n";
  const history = [
    ...ctx.history,
    { role: "user", content: `${opener}New messages in the room:\n\n${inbox}\n\nIt's your turn. Write your next message to the room.` },
  ];

  const { content, text } = await ask(system, history, (delta) => broadcast("delta", { id, delta }));
  const msg = { id, author: researcher.id, text, at: new Date().toISOString() };
  addMessage(msg);
  saveContext(researcher.id, { history: [...history, { role: "assistant", content }], seen: messages.length });
  fs.appendFileSync(
    path.join(RESEARCHERS_DIR, researcher.id, "notes.md"),
    `\n## ${msg.at}\n${text}\n`
  );
  broadcast("done", msg);
}

let busy = false;
async function exclusive(fn) {
  if (busy) throw Object.assign(new Error("The team is already talking - wait for them to finish."), { status: 409 });
  busy = true;
  broadcast("busy", true);
  try {
    return await fn();
  } finally {
    busy = false;
    broadcast("busy", false);
  }
}

async function runRound(only) {
  const team = loadResearchers();
  for (const r of team.filter((r) => !only || r.id === only)) await speak(r, team);
}

async function writePlan() {
  const id = `${Date.now()}-planner`;
  broadcast("start", { id, author: "planner" });
  const system = `You are the team lead. Turn the researchers' brainstorm into an actionable plan for the
agent-marketplace startup. Use Markdown with these sections: Vision (2-3 lines), Target users,
Core product (customer side / business side), MVP scope (what's in, what's out), Architecture sketch,
Business model, Risks & mitigations, Open questions, 30/60/90-day roadmap. Resolve disagreements
explicitly and say who argued what. Be specific and terse.\n\nFounder brief:\n${brief()}`;
  const { text } = await ask(
    system,
    [{ role: "user", content: `Brainstorm transcript:\n\n${transcriptText()}` }],
    (delta) => broadcast("delta", { id, delta })
  );
  fs.writeFileSync(PLAN_FILE, `# Agent Marketplace - Plan\n\n_Generated ${new Date().toISOString()} from the research chat._\n\n${text}\n`);
  const msg = { id, author: "planner", text: `Plan written to PLAN.md\n\n${text}`, at: new Date().toISOString() };
  addMessage(msg);
  broadcast("done", msg);
}

// --- HTTP -----------------------------------------------------------------
function readBody(req) {
  return new Promise((resolve) => {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => resolve(raw ? JSON.parse(raw) : {}));
  });
}

function json(res, status, body) {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}

// Long-running agent work: respond immediately, stream progress over SSE.
function background(res, fn) {
  if (busy) return json(res, 409, { error: "The team is already talking - wait for them to finish." });
  exclusive(fn).catch((err) => {
    console.error(err);
    broadcast("error", { error: err.message });
  });
  json(res, 202, { ok: true });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  try {
    if (req.method === "GET" && url.pathname === "/") {
      res.writeHead(200, { "content-type": "text/html" });
      return res.end(fs.readFileSync(path.join(here, "public", "index.html")));
    }
    if (req.method === "GET" && url.pathname === "/api/state") {
      return json(res, 200, { researchers: loadResearchers().map((r) => r.id), messages, busy });
    }
    // Long-poll: resolves as soon as there are messages past `since`.
    if (req.method === "GET" && url.pathname === "/api/wait") {
      const since = Number(url.searchParams.get("since")) || 0;
      await waitFor(() => messages.length > since, Number(url.searchParams.get("timeout")));
      return json(res, 200, { count: messages.length, messages: messages.slice(since) });
    }
    // An agent's unread messages (everything since its last inbox read, minus its own).
    if (req.method === "GET" && url.pathname === "/api/inbox") {
      const agent = url.searchParams.get("agent");
      if (!loadResearchers().some((r) => r.id === agent)) return json(res, 400, { error: `Unknown agent: ${agent}` });
      const from = cursors[agent] || 0;
      const unread = messages.slice(from).filter((m) => m.author !== agent);
      if (!url.searchParams.has("peek")) {
        cursors[agent] = messages.length;
        saveCursors();
      }
      return json(res, 200, { count: messages.length, turnsLeft: MAX_TURNS - turnsUsed(agent), messages: unread });
    }
    // Wake-up feed for the orchestrator: dispatch events with seq >= since.
    if (req.method === "GET" && url.pathname === "/api/dispatch") {
      const since = Number(url.searchParams.get("since")) || 0;
      await waitFor(() => dispatch.length > since, Number(url.searchParams.get("timeout")));
      return json(res, 200, { next: dispatch.length, events: dispatch.slice(since) });
    }
    if (req.method === "GET" && url.pathname === "/api/events") {
      res.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-cache", connection: "keep-alive" });
      res.write(": connected\n\n");
      listeners.add(res);
      req.on("close", () => listeners.delete(res));
      return;
    }
    if (req.method === "POST" && url.pathname === "/api/messages") {
      // External agents (e.g. Claude Code subagents) may post as a researcher.
      const { text, author: requested } = await readBody(req);
      if (!text?.trim()) return json(res, 400, { error: "Empty message" });
      const ids = loadResearchers().map((r) => r.id);
      if (requested && !ids.includes(requested)) return json(res, 400, { error: `Unknown researcher: ${requested}` });
      const author = requested || "you";
      const msg = { id: `${Date.now()}-${author}`, author, text: text.trim(), at: new Date().toISOString() };
      addMessage(msg);
      if (requested) {
        fs.appendFileSync(path.join(RESEARCHERS_DIR, author, "notes.md"), `\n## ${msg.at}\n${msg.text}\n`);
      }
      broadcast("done", msg);
      return json(res, 201, msg);
    }
    if (req.method === "POST" && url.pathname === "/api/round") {
      const { only } = await readBody(req);
      return background(res, () => runRound(only));
    }
    if (req.method === "POST" && url.pathname === "/api/plan") {
      return background(res, writePlan);
    }
    if (req.method === "POST" && url.pathname === "/api/reset") {
      if (busy) return json(res, 409, { error: "Busy" });
      messages = [];
      save();
      for (const r of loadResearchers()) fs.rmSync(contextFile(r.id), { force: true });
      cursors = {};
      saveCursors();
      dispatch = [];
      broadcast("reset", {});
      return json(res, 200, { ok: true });
    }
    json(res, 404, { error: "Not found" });
  } catch (err) {
    console.error(err);
    json(res, err.status || 500, { error: err.message });
  }
});

server.listen(PORT, () => console.log(`Research room: http://localhost:${PORT}`));
