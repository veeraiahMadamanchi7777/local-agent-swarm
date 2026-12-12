"""Fancy 1080x1920 reel about the local-agent-swarm research: motion graphics + synthesized soundtrack."""
import math, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, FPS = 1080, 1920, 30
BG_TOP, BG_BOT = (10, 12, 24), (4, 4, 8)
INK = (240, 240, 245)
MUTED = (135, 140, 160)
ACCENT = (110, 231, 183)
GOLD = (250, 204, 21)
RED = (248, 80, 90)
PANEL = (22, 24, 36)
COLORS = {
    "developer": (251, 113, 90), "senior-developer": (96, 165, 250), "lead-dev": (192, 132, 252),
    "principal-engineer": (74, 222, 128), "qa-tester": (250, 204, 21), "rogue-engineer": (244, 63, 94),
    "engineering-manager": (148, 163, 184), "director": (241, 245, 249), "prior-art-scout": (34, 211, 238),
    "you": ACCENT,
}
INITIALS = {"developer": "D", "senior-developer": "SD", "lead-dev": "LD", "principal-engineer": "PE",
            "qa-tester": "QA", "rogue-engineer": "RE", "engineering-manager": "EM", "director": "DIR",
            "prior-art-scout": "PS", "you": "YOU"}
AGENTS = list(INITIALS)[:9]


def font(size, weight="Regular", mono=False):
    f = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf" if mono else "/System/Library/Fonts/SFNS.ttf", size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


F = {k: font(*v) for k, v in {
    "mega": (124, "Heavy"), "hero": (92, "Bold"), "h1": (68, "Bold"), "h2": (48, "Semibold"), "body": (36, "Regular"),
    "name": (28, "Semibold"), "small": (28, "Regular"), "tiny": (24, "Medium"), "stat": (170, "Heavy"),
    "statlbl": (34, "Medium"), "init": (26, "Bold"), "init_s": (20, "Bold"),
}.items()}
MONO = font(28, mono=True)
MONO_B = font(32, "Bold", mono=True)
MONO_BIG = font(40, "Bold", mono=True)


# ---------- helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def back(t):  # overshoot ease
    t = clamp(t)
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def seg(t, a, b):
    return ease((t - a) / (b - a))


def mix(c, a, bg=(0, 0, 0)):
    return tuple(int(bg[i] + (c[i] - bg[i]) * clamp(a)) for i in range(3))


def wrap(d, text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if d.textlength(trial, font=f) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def tw(d, text, f):
    return d.textlength(text, font=f)


class Canvas:
    """Base image + an additive glow layer that gets blurred and screened on top."""

    def __init__(self, base):
        self.img = base
        self.d = ImageDraw.Draw(self.img)
        self.glow = Image.new("RGB", (W // 4, H // 4), (0, 0, 0))
        self.g = ImageDraw.Draw(self.glow)

    def glow_ellipse(self, box, color):
        self.g.ellipse([v / 4 for v in box], fill=color)

    def glow_text(self, xy, text, f, color):
        # cheap: draw a fat blob behind the text's bbox region using a scaled font draw
        x, y = xy
        small = font(max(8, int(f.size / 4)), "Heavy")
        self.g.text((x / 4, y / 4), text, font=small, fill=color)

    def glow_line(self, a, b, color, width=8):
        self.g.line([a[0] / 4, a[1] / 4, b[0] / 4, b[1] / 4], fill=color, width=max(1, width // 4))

    def glow_rect(self, box, color, r=20):
        self.g.rounded_rectangle([v / 4 for v in box], r // 4, fill=color)

    def finish(self):
        g = self.glow.filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR)
        return ImageChops.add(self.img, g)

    def text_c(self, y, text, f, color, glow=None):
        if color == (0, 0, 0):
            return 0
        x = (W - tw(self.d, text, f)) / 2
        if glow:
            self.glow_text((x, y), text, f, glow)
        self.d.text((x, y), text, font=f, fill=color)
        return x


# ---------- background: gradient + drifting particles + faint grid
_grad = None
random.seed(7)
PARTICLES = [(random.random() * W, random.random() * H, random.uniform(1.2, 3.2), random.uniform(8, 30),
              random.random() * 6.28) for _ in range(70)]


def background(T):
    global _grad
    if _grad is None:
        arr = np.zeros((H, W, 3), np.uint8)
        for i in range(3):
            arr[..., i] = np.linspace(BG_TOP[i], BG_BOT[i], H)[:, None]
        _grad = Image.fromarray(arr)
        gd = ImageDraw.Draw(_grad)
        for x in range(0, W, 90):
            gd.line((x, 0, x, H), fill=(18, 20, 34))
        for y in range(0, H, 90):
            gd.line((0, y, W, y), fill=(18, 20, 34))
    img = _grad.copy()
    d = ImageDraw.Draw(img)
    for (x, y, r, sp, ph) in PARTICLES:
        yy = (y - T * sp) % H
        xx = x + 12 * math.sin(T * 0.6 + ph)
        a = 0.35 + 0.35 * math.sin(T * 1.3 + ph)
        d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=mix(ACCENT, a * 0.5, (12, 14, 26)))
    return img


# ---------- scene 1: hook
def s_hook(c, t, dur):
    lines = [("9 AI agents.", INK, 0.15), ("1 chat room.", INK, 0.95), ("Zero shared memory.", ACCENT, 1.75)]
    for i, (txt, col, t0) in enumerate(lines):
        p = (t - t0) / 0.35
        if p <= 0:
            continue
        s = back(p)
        f = font(int(90 * (0.6 + 0.4 * s)), "Heavy")
        y = 620 + i * 150 + (1 - clamp(s)) * 40
        c.text_c(y, txt, f, mix(col, ease(p)), glow=mix(col, 0.55 * ease(p)) if i == 2 else None)
    q = seg(t, 2.8, 3.3)
    c.text_c(1140, "What happens when they research together?", F["h2"] if False else F["body"], mix(MUTED, q))


# ---------- scene 2: network
CX, CY, R = 540, 1030, 360


def node_pos(i):
    a = -math.pi / 2 + i * 2 * math.pi / 9
    return CX + R * math.cos(a), CY + R * math.sin(a)


def draw_node(c, i, scale, alpha, lit=0.0):
    name = AGENTS[i]
    x, y = node_pos(i)
    r = 46 * scale
    col = COLORS[name]
    if lit > 0:
        c.glow_ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), mix(col, lit))
        c.d.ellipse((x - r - 14, y - r - 14, x + r + 14, y + r + 14), outline=mix(col, lit), width=4)
    c.d.ellipse((x - r, y - r, x + r, y + r), fill=mix(col, alpha, BG_TOP))
    ini = INITIALS[name]
    f = F["init"] if len(ini) <= 2 else F["init_s"]
    c.d.text((x - tw(c.d, ini, f) / 2, y - f.size * 0.62), ini, font=f, fill=mix((10, 10, 16), alpha, BG_TOP))
    lbl = name
    c.d.text((x - tw(c.d, lbl, F["tiny"]) / 2, y + r + 12), lbl, font=F["tiny"], fill=mix(MUTED, alpha * 0.95, BG_TOP))


def dashed_circle(d, x, y, r, color, n=18):
    for k in range(n):
        a0 = k * 360 / n
        d.arc((x - r, y - r, x + r, y + r), a0, a0 + 360 / n * 0.55, fill=color, width=3)


def s_network(c, t, dur):
    cap = [("Each agent has a private mind.", 0.0, 1.7), ("The only shared channel: one chat room.", 1.7, 3.2),
           ("A notifier wakes only who's @mentioned.", 3.2, 5.0), ("A DECISION wakes everyone.", 5.0, 9.0)]
    for txt, a, b in cap:
        p = seg(t, a, a + 0.3) * (1 - seg(t, b - 0.2, b))
        if p > 0:
            c.text_c(330 + (1 - p) * 20, txt, F["h2"] if len(txt) < 34 else F["body"], mix(INK, p))
    # hub
    hp = seg(t, 1.6, 2.1)
    if hp > 0:
        hr = 92 * back((t - 1.6) / 0.5)
        c.glow_ellipse((CX - hr * 1.6, CY - hr * 1.6, CX + hr * 1.6, CY + hr * 1.6), mix(ACCENT, 0.35 * hp))
        c.d.ellipse((CX - hr, CY - hr, CX + hr, CY + hr), fill=mix((18, 40, 34), hp, BG_TOP), outline=mix(ACCENT, hp), width=4)
        c.d.text((CX - tw(c.d, "#room", MONO_B) / 2, CY - 20), "#room", font=MONO_B, fill=mix(ACCENT, hp))
    # spokes
    for i in range(9):
        sp = seg(t, 1.8 + i * 0.08, 2.6 + i * 0.08)
        if sp > 0:
            x, y = node_pos(i)
            ex, ey = x + (CX - x) * sp, y + (CY - y) * sp
            c.d.line((x, y, ex, ey), fill=mix(ACCENT, 0.35, BG_TOP), width=3)
    # pulses
    scout, director = AGENTS.index("prior-art-scout"), AGENTS.index("director")
    focus = 0.0
    lit = {}
    def pulse(src, dst, a, b, col):
        p = (t - a) / (b - a)
        if 0 <= p <= 1:
            pe = ease(p)
            x = src[0] + (dst[0] - src[0]) * pe
            y = src[1] + (dst[1] - src[1]) * pe
            c.glow_ellipse((x - 40, y - 40, x + 40, y + 40), col)
            c.d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=col)
    pulse(node_pos(director), (CX, CY), 3.3, 3.85, ACCENT)
    pulse((CX, CY), node_pos(scout), 3.9, 4.45, COLORS["prior-art-scout"])
    if 3.3 <= t < 5.0:
        focus = seg(t, 3.4, 3.8) * (1 - seg(t, 4.8, 5.0))
        lit[scout] = seg(t, 4.4, 4.6) * (1 - seg(t, 4.8, 5.0))
        if t > 4.45:
            ap = seg(t, 4.45, 4.7)
            sx, sy = node_pos(scout)
            c.d.text((sx - 170, sy - 120), "@prior-art-scout", font=MONO_B, fill=mix(COLORS["prior-art-scout"], ap))
    # @all burst
    if t >= 5.2:
        pulse(node_pos(director), (CX, CY), 5.2, 5.6, GOLD)
        for i in range(9):
            if i != director:
                pulse((CX, CY), node_pos(i), 5.65, 6.15, GOLD)
                lit[i] = seg(t, 6.1, 6.25) * (1 - seg(t, 6.6, 7.0))
        if t > 5.2:
            ap = seg(t, 5.2, 5.5)
            c.text_c(CY + R + 150, "DECISION vN  →  everyone acks", MONO_BIG, mix(GOLD, ap), glow=mix(GOLD, 0.4 * ap))
    # nodes and private-mind rings
    for i in range(9):
        p = (t - 0.15 - i * 0.1) / 0.4
        if p <= 0:
            continue
        s = back(p)
        dim = 1 - 0.65 * focus if i not in (scout, director) else 1.0
        draw_node(c, i, s, ease(p) * dim, lit.get(i, 0))
        rp = seg(t, 0.4 + i * 0.1, 0.9 + i * 0.1) * (1 - seg(t, 1.6, 2.0))
        if rp > 0:
            x, y = node_pos(i)
            dashed_circle(c.d, x, y, 76, mix(COLORS[AGENTS[i]], rp * 0.7, BG_TOP))


# ---------- scene 3: sessions
SESSIONS = [
    ("01", "Agent marketplace", "Killed its own brief. Pivoted to an AI receptionist for plumbers.", "49 msgs", (96, 165, 250)),
    ("02", "Hackathon: ship to prod", "CI Failure Triage bot. ~100 eng-hours/week saved.", "64 msgs", (192, 132, 252)),
    ("03", "Agent-to-agent security", "LEASH: every hop signed, scoped and holder-bound.", "109 msgs", ACCENT),
]


def s_sessions(c, t, dur):
    p = seg(t, 0, 0.4)
    c.text_c(300, "3 research sessions", F["h1"], mix(INK, p))
    c.text_c(390, "Each one starts with clean context.", F["body"], mix(MUTED, seg(t, 0.3, 0.7)))
    for i, (num, title, out, msgs, col) in enumerate(SESSIONS):
        a = 0.6 + i * 0.75
        q = (t - a) / 0.55
        if q <= 0:
            continue
        e = back(q)
        x0 = 70 + (1 - clamp(e)) * 700 if q < 1 else 70
        y0 = 520 + i * 330
        x1, y1 = x0 + 940, y0 + 290
        al = ease(q)
        c.glow_rect((x0 - 10, y0 - 10, x1 + 10, y0 + 6), mix(col, 0.25 * al), 30)
        c.d.rounded_rectangle((x0, y0, x1, y1), 28, fill=mix(PANEL, al, BG_TOP), outline=mix(col, al * 0.8, BG_TOP), width=3)
        c.d.text((x0 + 36, y0 + 28), num, font=font(84, "Heavy"), fill=mix(col, al, BG_TOP))
        c.d.text((x0 + 180, y0 + 40), title, font=F["h2"], fill=mix(INK, al, BG_TOP))
        for j, line in enumerate(wrap(c.d, out, F["body"], 700)):
            c.d.text((x0 + 180, y0 + 116 + j * 48), line, font=F["body"], fill=mix(MUTED, al, BG_TOP))
        bw = tw(c.d, msgs, MONO) + 36
        c.d.rounded_rectangle((x1 - bw - 28, y0 + 30, x1 - 28, y0 + 78), 24, fill=mix(col, al * 0.22, PANEL))
        c.d.text((x1 - bw - 10, y0 + 38), msgs, font=MONO, fill=mix(col, al, PANEL))


# ---------- scene 4: chat replay
CHAT = [
    ("msg", "senior-developer", "Policy-enforcing proxy between agents. One chokepoint."),
    ("msg", "rogue-engineer", "Three of you converged on \"build a gateway\" in 3 messages. That's the box."),
    ("wake", "prior-art-scout", ""),
    ("msg", "prior-art-scout", "LANDSCAPE SCAN: tenuo already ships attenuating warrants. Fork it, don't rebuild."),
    ("msg", "you", "Gap: our tokens are bearer tokens. Nothing proves who's holding them."),
    ("msg", "qa-tester", "+1. 13 stolen-token attacks. Every one must 403."),
    ("msg", "principal-engineer", "I concede: use ±5s. Your argument wins."),
    ("decision", "director", "DECISION v7 (FINAL): ship LEASH. No bearer tokens."),
]
CHAT_T0, CHAT_STEP, TYPE_LEAD = 0.5, 1.25, 0.5
BW = 800
TYPE_H = 74


def chat_times(i):
    a = CHAT_T0 + i * CHAT_STEP
    return a, a + (0 if CHAT[i][0] == "wake" else TYPE_LEAD)


def bubble_h(d, kind, text):
    if kind == "wake":
        return 50
    f = MONO_B if kind == "decision" else F["body"]
    return 66 + len(wrap(d, text, f, BW - 56)) * 48 + 22


def s_chat(c, t, dur):
    d = c.d
    items = []
    for i, (kind, who, text) in enumerate(CHAT):
        ts, ta = chat_times(i)
        if t < ts:
            continue
        if t < ta:
            items.append(("typing", who, "", seg(t, ts, ts + 0.25), TYPE_H))
        else:
            full = bubble_h(d, kind, text)
            pe = seg(t, ta, ta + 0.35)
            hh = full if kind == "wake" else TYPE_H + (full - TYPE_H) * pe
            items.append((kind, who, text, pe if kind == "wake" else 1.0, hh))
    y = 1560
    for kind, who, text, p, h in reversed(items):
        y -= (h + 22) * (p if kind in ("wake", "typing") else 1)
        if y + h < 400:
            break
        mine = who == "you"
        ax = W - 70 - 30 if mine else 70 + 30
        x0 = W - 70 - 70 - BW if mine else 70 + 70
        if kind == "wake":
            label = f"→ notifier wakes @{who} only"
            d.text((x0, y + 8), label, font=MONO, fill=mix(ACCENT, p * 0.9, BG_TOP))
            continue
        col = COLORS[who]
        # avatar
        d.ellipse((ax - 28, y, ax + 28, y + 56), fill=mix(col, p, BG_TOP))
        ini = INITIALS[who]
        fi = F["init_s"]
        d.text((ax - tw(d, ini, fi) / 2, y + 15), ini, font=fi, fill=(10, 10, 16))
        if kind == "typing":
            bw = 140
            bx = x0 + BW - bw if mine else x0
            d.rounded_rectangle((bx, y, bx + bw, y + h), 26, fill=mix(PANEL, p, BG_TOP), outline=mix((50, 54, 72), p, BG_TOP), width=2)
            for k in range(3):
                bob = math.sin(t * 10 - k * 0.9)
                d.ellipse((bx + 36 + k * 30 - 8, y + h / 2 - 8 - bob * 6, bx + 36 + k * 30 + 8, y + h / 2 + 8 - bob * 6),
                          fill=mix(MUTED, p, PANEL))
            continue
        dec = kind == "decision"
        fill = (20, 46, 38) if mine else ((44, 36, 10) if dec else PANEL)
        border = GOLD if dec else (ACCENT if mine else (50, 54, 72))
        if dec:
            c.glow_rect((x0, y, x0 + BW, y + h), mix(GOLD, 0.35), 26)
        d.rounded_rectangle((x0, y, x0 + BW, y + h), 26, fill=fill, outline=border, width=3 if dec or mine else 2)
        d.text((x0 + 28, y + 18), "you (the human founder)" if mine else who, font=F["name"], fill=col)
        f = MONO_B if dec else F["body"]
        full_lines = wrap(d, text, f, BW - 56)
        vis = int(clamp((h - 66 - 22) / 48 + 0.001, 0, len(full_lines)))
        for j, line in enumerate(full_lines[:max(vis, 0)]):
            d.text((x0 + 28, y + 62 + j * 48), line, font=f, fill=INK)
    # header with mask
    hdr = Image.new("RGB", (W, 400), BG_TOP)
    c.img.paste(background(0).crop((0, 0, W, 400)), (0, 0))
    hd = ImageDraw.Draw(c.img)
    a = seg(t, 0, 0.4)
    hd.text((70, 250), "# hackathon-03", font=F["h2"], fill=mix(INK, a, BG_TOP))
    hd.ellipse((W - 220, 268, W - 204, 284), fill=mix(ACCENT, a * (0.6 + 0.4 * math.sin(t * 5)), BG_TOP))
    hd.text((W - 190, 258), "9 online", font=F["small"], fill=mix(MUTED, a, BG_TOP))
    hd.text((70, 316), "agent-to-agent security", font=F["small"], fill=mix(MUTED, a, BG_TOP))
    hd.line((70, 378, W - 70, 378), fill=mix((50, 54, 72), a, BG_TOP), width=2)


# ---------- scene 5: decision timeline
VERS = [("v1", "Custom JWT tokens"), ("v2", "Fork tenuo, don't rebuild"), ("v3", "Holder-bound proof-of-possession"),
        ("v4", "Crossed in flight with the acks"), ("v5", "Replaced 70 seconds later"), ("v6", "The founder's 9 fixes"),
        ("v7", "Uses pool. Stateless-first.")]
TL_Y0, TL_STEP, TL_X = 470, 160, 190
TL_T0, TL_DT = 0.5, 0.62


def s_timeline(c, t, dur):
    d = c.d
    c.text_c(260, "7 versions of one decision", F["h1"], mix(INK, seg(t, 0, 0.4)))
    c.text_c(350, "Each new version replaced the last one entirely.", F["body"], mix(MUTED, seg(t, 0.2, 0.6)))
    y_end = TL_Y0 + 6 * TL_STEP
    d.line((TL_X, TL_Y0, TL_X, y_end), fill=(40, 44, 62), width=6)
    prog = clamp((t - TL_T0) / (TL_DT * 6))
    yp = TL_Y0 + (y_end - TL_Y0) * prog
    if t > TL_T0:
        d.line((TL_X, TL_Y0, TL_X, yp), fill=ACCENT, width=6)
        c.glow_line((TL_X, TL_Y0), (TL_X, yp), mix(ACCENT, 0.5), 20)
    for i, (v, lbl) in enumerate(VERS):
        y = TL_Y0 + i * TL_STEP
        hit = TL_T0 + i * TL_DT
        p = seg(t, hit, hit + 0.3)
        final = i == 6
        col = GOLD if final else ACCENT
        r = 26
        if p > 0:
            c.glow_ellipse((TL_X - 60, y - 60, TL_X + 60, y + 60), mix(col, 0.5 * p))
        d.ellipse((TL_X - r, y - r, TL_X + r, y + r), fill=mix(col, p, (40, 44, 62)) if p > 0 else (40, 44, 62))
        x = TL_X + 70 + (1 - p) * 40
        d.text((x, y - 44), v, font=MONO_BIG, fill=mix(col, p, BG_BOT))
        d.text((x + 90, y - 36), lbl, font=F["body"], fill=mix(INK if not final else GOLD, p, BG_BOT))
    # founder alert between v2 and v3
    ap = seg(t, TL_T0 + 1.5 * TL_DT, TL_T0 + 1.5 * TL_DT + 0.3)
    if ap > 0:
        y = TL_Y0 + 1.5 * TL_STEP
        shake = math.sin(t * 60) * 6 * (1 - seg(t, TL_T0 + 1.5 * TL_DT + 0.3, TL_T0 + 1.5 * TL_DT + 0.7))
        bx0, bx1 = 300 + shake, 1010 + shake
        c.glow_rect((bx0, y - 34, bx1, y + 34), mix(RED, 0.45 * ap), 30)
        d.rounded_rectangle((bx0, y - 34, bx1, y + 34), 30, fill=mix((60, 14, 20), ap, BG_BOT), outline=mix(RED, ap, BG_BOT), width=3)
        d.text((bx0 + 28, y - 20), "! Founder: \"these are bearer tokens\"", font=F["name"], fill=mix((255, 200, 205), ap, BG_BOT))
    # FINAL stamp
    sp = (t - (TL_T0 + 6 * TL_DT + 0.25)) / 0.35
    if sp > 0:
        s = back(sp)
        y = y_end + 120
        txt = "FINAL · there is no v8"
        f = font(int(54 * (2 - clamp(s))), "Heavy") if sp < 1 else font(54, "Heavy")
        c.text_c(y, txt, f, mix(GOLD, ease(sp)), glow=mix(GOLD, 0.5 * ease(sp)))


# ---------- scene 6: stats
STATS = [(222, "messages", ACCENT), (16, "security findings", RED), (7, "decision versions", GOLD),
         (0, "shared context", (96, 165, 250))]


def s_stats(c, t, dur):
    c.text_c(300, "By the numbers", F["h1"], mix(INK, seg(t, 0, 0.4)))
    for i, (n, lbl, col) in enumerate(STATS):
        a = 0.3 + i * 0.35
        p = seg(t, a, a + 0.4)
        if p <= 0:
            continue
        cx = 290 if i % 2 == 0 else 790
        cy = 560 + (i // 2) * 420
        val = int(round(n * seg(t, a, a + 1.1)))
        txt = str(val)
        x = cx - tw(c.d, txt, F["stat"]) / 2
        c.glow_text((x, cy + (1 - p) * 30), txt, F["stat"], mix(col, 0.5 * p))
        c.d.text((x, cy + (1 - p) * 30), txt, font=F["stat"], fill=mix(col, p, BG_TOP))
        c.d.text((cx - tw(c.d, lbl, F["statlbl"]) / 2, cy + 210), lbl, font=F["statlbl"], fill=mix(INK, p, BG_TOP))
    q = seg(t, 2.3, 2.7)
    c.text_c(1450, "3 design docs. Every word is in the repo.", F["body"], mix(MUTED, q))


# ---------- scene 7: CTA
def s_cta(c, t, dur):
    p = seg(t, 0, 0.5)
    pulse = 0.5 + 0.5 * math.sin(t * 3)
    c.text_c(560 + (1 - p) * 30, "local-agent-swarm", font(88, "Heavy"), mix(INK, p), glow=mix(ACCENT, (0.3 + 0.25 * pulse) * p))
    q = seg(t, 0.5, 0.9)
    c.text_c(700, "Isolated agents. One chat room.", F["h2"], mix(ACCENT, q))
    c.text_c(770, "Real plans.", F["h2"], mix(ACCENT, q))
    r = seg(t, 1.1, 1.6)
    if r > 0:
        x0, y0, x1, y1 = 80, 950, W - 80, 1150
        c.glow_rect((x0, y0, x1, y1), mix(ACCENT, (0.2 + 0.2 * pulse) * r), 30)
        c.d.rounded_rectangle((x0, y0, x1, y1), 30, fill=mix(PANEL, r, BG_TOP), outline=mix(ACCENT, r, BG_TOP), width=3)
        c.text_c(990, "github.com/veeraiahMadamanchi7777", MONO_B, mix(INK, r))
        c.text_c(1050, "/local-agent-swarm", MONO_BIG, mix(ACCENT, r))
    s = seg(t, 1.8, 2.3)
    c.text_c(1220, "Open source · runs locally · link in bio", F["small"], mix(MUTED, s))


SCENES = [("hook", s_hook, 4.0), ("network", s_network, 7.2), ("sessions", s_sessions, 5.6), ("chat", s_chat, 11.2),
          ("timeline", s_timeline, 6.6), ("stats", s_stats, 4.6), ("cta", s_cta, 5.4)]
STARTS, acc = [], 0.0
for _, _, dur in SCENES:
    STARTS.append(acc)
    acc += dur
TOTAL = acc
NFRAMES = int(TOTAL * FPS)
TRANS = 0.3


def render(k):
    T = k / FPS
    idx = max(i for i, s in enumerate(STARTS) if s <= T + 1e-9)
    name, fn, dur = SCENES[idx]
    t = T - STARTS[idx]
    c = Canvas(background(T))
    fn(c, t, dur)
    img = c.finish()
    # transition: zoom-in + fade on enter, fade on exit
    if t < TRANS and idx > 0:
        p = ease(t / TRANS)
        sc = 1.06 - 0.06 * p
        big = img.resize((int(W * sc), int(H * sc)), Image.BILINEAR)
        ox, oy = (big.width - W) // 2, (big.height - H) // 2
        img = Image.blend(background(T), big.crop((ox, oy, ox + W, oy + H)), p)
    if t > dur - TRANS and idx < len(SCENES) - 1:
        img = Image.blend(img, background(T), ease((t - (dur - TRANS)) / TRANS))
    if idx == len(SCENES) - 1 and t > dur - 0.6:
        img = Image.blend(img, Image.new("RGB", (W, H)), ease((t - (dur - 0.6)) / 0.6))
    # progress bar
    ImageDraw.Draw(img).rectangle((0, H - 6, int(W * T / TOTAL), H), fill=ACCENT)
    return img.tobytes()


# ---------- audio
SR = 44100


def make_audio(path):
    n = int(TOTAL * SR) + SR
    out = np.zeros(n)
    tt = np.arange(n) / SR
    bpm = 116
    beat = 60 / bpm

    def add(sig, at, gain=1.0):
        i = int(at * SR)
        j = min(n, i + len(sig))
        if i < n:
            out[i:j] += sig[: j - i] * gain

    def env(length, attack=0.005, decay=0.3):
        x = np.arange(int(length * SR)) / SR
        return np.minimum(1, x / attack) * np.exp(-x / decay)

    # pad: Am - F - C - G, 2 bars each
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 261.63, 329.63], [196.0, 246.94, 293.66]]
    bar = beat * 4
    k = 0
    tpos = 0.0
    while tpos < TOTAL + 1:
        ch = chords[k % 4]
        L = bar * 2
        x = np.arange(int(L * SR)) / SR
        sig = sum(np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 1.003 * x) + 0.2 * np.sin(4 * np.pi * f * x) for f in ch)
        e = np.minimum(1, x / 0.6) * np.minimum(1, (L - x) / 0.6)
        add(sig * e, tpos, 0.025)
        # bass, 8th-note pulse on the root
        root = ch[0] / 2
        for b in range(int(L / (beat / 2))):
            bx = np.arange(int(beat / 2 * SR)) / SR
            add(np.sin(2 * np.pi * root * bx) * env(beat / 2, 0.003, 0.12), tpos + b * beat / 2, 0.16)
        tpos += L
        k += 1
    drums_on, hats_on, drums_off = STARTS[1], STARTS[2], TOTAL - 2.5
    kx = np.arange(int(0.35 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 * kx + 90 * (1 - np.exp(-kx * 30)) / 30)) * np.exp(-kx * 9)
    rng = np.random.default_rng(1)
    hat = rng.standard_normal(int(0.05 * SR))
    hat = np.diff(hat, prepend=0) * env(0.05, 0.001, 0.015)
    clap = rng.standard_normal(int(0.2 * SR)) * env(0.2, 0.002, 0.06)
    b = 0
    while b * beat < TOTAL:
        at = b * beat
        if drums_on <= at < drums_off:
            add(kick, at, 0.55)
            if b % 2 == 1:
                add(clap, at, 0.12)
        if hats_on <= at < drums_off:
            add(hat, at + beat / 2, 0.25)
        b += 1
    # sfx
    def pop(at, f=880, g=0.18):
        x = np.arange(int(0.12 * SR)) / SR
        add(np.sin(2 * np.pi * (f + 600 * np.exp(-x * 40)) * x) * env(0.12, 0.002, 0.04), at, g)

    def whoosh(at, g=0.18):
        L = 0.5
        x = np.arange(int(L * SR)) / SR
        nz = rng.standard_normal(len(x))
        nz = np.convolve(nz, np.ones(12) / 12, mode="same")
        e = np.sin(np.pi * x / L) ** 2
        add(nz * e, at - 0.25, g)

    def boom(at, g=0.5):
        x = np.arange(int(1.2 * SR)) / SR
        add(np.sin(2 * np.pi * (38 + 60 * np.exp(-x * 6)) * x) * np.exp(-x * 2.5), at, g)

    for s in STARTS[1:]:
        whoosh(s, 0.22)
    for i, t0 in enumerate([0.15, 0.95, 1.75]):
        boom(t0, 0.45 if i < 2 else 0.6)
        pop(t0, 520, 0.12)
    sN = STARTS[1]
    for i in range(9):
        pop(sN + 0.15 + i * 0.1, 700 + i * 60, 0.08)
    pop(sN + 3.85, 1200, 0.15)
    pop(sN + 4.45, 1500, 0.2)
    boom(sN + 6.15, 0.35)
    for i in range(3):
        pop(STARTS[2] + 0.6 + i * 0.75, 600, 0.14)
    for i in range(len(CHAT)):
        _, ta = chat_times(i)
        pop(STARTS[3] + ta, 1000 if CHAT[i][1] != "you" else 700, 0.14)
    boom(STARTS[3] + chat_times(len(CHAT) - 1)[1], 0.4)
    for i in range(7):
        pop(STARTS[4] + TL_T0 + i * TL_DT, 500 + i * 90, 0.15)
    boom(STARTS[4] + TL_T0 + 1.5 * TL_DT, 0.4)
    boom(STARTS[4] + TL_T0 + 6 * TL_DT + 0.25, 0.55)
    for i in range(4):
        a = STARTS[5] + 0.3 + i * 0.35
        for k2 in range(8):
            pop(a + k2 * 0.12, 1800 + k2 * 80, 0.035)
    boom(STARTS[6], 0.4)
    # master: fade, soft clip
    out = out[: int(TOTAL * SR)]
    fade = np.ones_like(out)
    fl = int(1.2 * SR)
    fade[-fl:] = np.linspace(1, 0, fl)
    fade[: int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR))
    out = np.tanh(out * fade * 1.4) * 0.85
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    out_path = sys.argv[1]
    if len(sys.argv) > 2:  # preview single frames: script out.png T
        T = float(sys.argv[2])
        Image.frombytes("RGB", (W, H), render(int(T * FPS))).save(out_path)
        sys.exit()
    wav = out_path + ".wav"
    make_audio(wav)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17",
                           "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                           out_path], stdin=subprocess.PIPE)
    with Pool(7) as pool:
        for buf in pool.imap(render, range(NFRAMES), chunksize=6):
            ff.stdin.write(buf)
    ff.stdin.close()
    ff.wait()
    print("done", round(TOTAL, 1), "s")
