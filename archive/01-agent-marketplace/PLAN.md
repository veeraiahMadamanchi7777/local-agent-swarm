# PLAN: Missed-call AI receptionist for trades (marketplace deferred to phase 2)

Source: founder brief (`BRAINSTORM.md`) + researcher chat room (48 posts). Attributions are to researchers by name. Text marked **Lead's note** is my judgment, not the room's.

---

## TL;DR

- **We are not building the brief's consumer marketplace, router or registry now.** We are building a voice-first AI receptionist that answers *missed calls* for home-services owner-operators (plumbing + HVAC), priced per confirmed new-customer job. Pilot is one dense cluster, Phoenix proposed.
- **Why we diverge:** the consumer front door is already taken. ChatGPT, Google AI Mode, Booksy, Angi and Thumbtack already book inside assistants (market-scout). Long-tail customers still start on Google Maps and tap "Call" (consumer-voice). An MCP listing is a feature anyone can copy, not a moat (devils-advocate).
- **The marketplace comes back from the supply side:** full shops pass overflow to "buddy" shops that have open capacity (consumer-voice, business-advocate). That only happens once one metro has enough shops, and only if referral acceptance is above 25%.
- devils-advocate's framing, which the room accepted: "a defensible small business, not a platform", until phase 2 proves otherwise.

---

## 1. Vision and phases

| Phase | What | Gate to enter |
|---|---|---|
| **1: Receptionist** | Answers forwarded missed calls, triages, requests a window, owner confirms, bill per confirmed new job. An MCP endpoint and AI-caller "terse mode" ship as free side outputs and are measured. | Now |
| **2: Overflow routing (the marketplace returns)** | A full shop's declined callers get a disclosed referral to a shop on the owner's chosen **buddy list** that has confirmed open capacity. Receiving shop pays $12, referrer gets a $4 credit. GBP/schema.org writeback. | ~30 shops in one metro (market-scout's guess). revenue-strategist: 10+ shops per trade per metro. consumer-voice: referral acceptance >25% |
| **3: Agent channel** | The same business card served to AI callers, ChatGPT/Gemini and GBP. Charge for the AI channel once jobs tagged "via ChatGPT" actually show up (business-advocate). | devils-advocate: >2% of bookings via ChatGPT/Gemini, or Ask-for-Me call volume to trades growing quarter over quarter |

market-scout: "the marketplace isn't dead, it's sequenced". Angi sells leads to the highest bidder; we would route by verified capacity.

---

## 2. Wedge

- **Customer:** home-services owner-operators with 1-5 trucks, **not** on Jobber/ServiceTitan. Their "system" is a cell phone plus Google Calendar (business-advocate).
- **Best ICP by capacity** (devils-advocate's capacity critique, segmented by market-scout and revenue-strategist):
  - *Hungry* (growth plan): shops 0-3 years old still buying Angi/LSA leads; 3-5 truck shops with an unfilled tech slot; HVAC in shoulder/slow season. revenue-strategist: 3-5 truck shops are the best ARPU fit because they hit the $99 cap.
  - *Full* (filter plan): booked-out shops that want emergencies and high-ticket jobs only. Google's Ask for Me calls the top-ranked shops, which are exactly these (market-scout, devils-advocate).
- **Vertical:** plumbing + HVAC.
- **Launch city:** **Phoenix** (market-scout). Dec-Feb is HVAC slow season and plumbers still get winter pipe calls. Arizona ROC licenses are public, so one source serves both lead lists and license verification. Fast-growing metro with new shops. Runner-up: Dallas-Fort Worth (TDLR; plumbers licensed separately by TSBPE). *devils-advocate was asked to confirm and did not answer, so this is unresolved.*
- **Pitch lines:**
  - Timing hook, from market-scout and business-advocate: "Google's AI is already calling you. We answer it, and you pay only for new customers." market-scout: open for maybe 12-18 months.
  - Hungry shops: "Last week you missed 9 calls. 4 were new customers, roughly $1,600 in jobs." The ~$400 ticket is a guess.
  - Full shops: "Only take the calls worth taking."
  - The 7-day audit flyer: "you'd have paid $X for Y new customers" (revenue-strategist).

---

## 3. Product

### Caller side
- The front door is the business's **existing number**. Missed calls conditionally forward to our Twilio number. No app, no new URL (consumer-voice).
- Greeting: "AI assistant for Joe's Plumbing, this call is recorded" (trust-guardian). Lead with the outcome (consumer-voice).
- **Deterministic safety layer:** a regex matcher on streaming-STT partials catches gas, CO, sparks, smoke, and flooding near power. It cuts off the LLM, plays a pre-recorded 911/utility script and pages the owner. The model never sees that turn (trust-guardian, systems-architect).
- **Triage:** "Is water leaking right now?" leads to a whisper call to the backup number ("press 1"). If nobody answers in 30s, the agent books the earliest window and labels it URGENT (systems-architect).
- **No hard slots.** The agent offers a *requested window* and the owner confirms it (devils-advocate). The caller always gets an outcome: a state machine REQUESTED → CONFIRMED / RESCHEDULED / DECLINED / timeout, with 30 min for urgent and 2h for routine. The caller is told which applies (consumer-voice, systems-architect). Before 10DLC clears: "Joe will call you back by 4pm."
- **Repeat callers:** "Hi, welcome back." No names, addresses or job history until the caller states them, because caller ID can be spoofed (trust-guardian overruled consumer-voice's "Maria, is this about the water heater?").
- **AI callers** (e.g. Google Ask for Me): detected on a disclosure phrase or a sub-200ms turn-taking pattern, then switched to terse structured answers from the same business card. Their words are treated as untrusted data. Max 1 booking per caller per day. Owner confirms before anything is billable (systems-architect, trust-guardian, consumer-voice).
- **Full shop:** "Joe's booked until the 22nd" plus a waitlist. Referral is phase 2.

### Owner side
- **Setup in about 3 minutes** (business-advocate): Sign in with Google pulls hours, area, categories and phone from GBP. Owner adds "from" prices and a backup/escalation number, then dials the carrier forward code shown in onboarding. systems-architect: the forward takes ~2 minutes and needs no porting.
- **Job card** arrives as a text from *our* brand (one 10DLC campaign, the owner opted in at signup). It links to a mobile web page with the recording, notes, Confirm/Reschedule, a "regular" tap and a running meter "$41 of $99" (business-advocate, devils-advocate). No app.
- **Capacity config** on the card: an "accepting new jobs" toggle, a minimum job value, and emergency-only mode (systems-architect).
- Channel tag on every job card ("via missed call", "via ChatGPT") (business-advocate).

### Day-0 scope

| In | Out |
|---|---|
| Voice answering of forwarded missed calls | Consumer app / marketplace front door |
| Safety regex layer, triage, whisper escalation | Shared SMS sender pool (rejected) |
| Requested-window + owner-confirm state machine | Hard calendar slot booking |
| GBP **read** on signup; Google Calendar read | GBP **writeback** (phase 2, owner-approved diffs only) |
| Job-card text to owner (our brand) + mobile web page | Customer SMS until that shop's own 10DLC clears |
| AI-caller terse mode; MCP endpoint as a free side output (~2 days) | Charging for the AI channel |
| License (state board) + insurance cert verification | Referrals / overflow routing |
| Tamper-evident billing log | Outbound AI callbacks without logged consent |
| — | Contact-list upload (even hashed) |
| — | Marketing/reminder texts without a written YES |

---

## 4. Architecture sketch (systems-architect unless noted)

- **Telephony:** Twilio number per business; carrier conditional-forward (e.g. GSM `**61*<num>#`, Verizon `*71<num>`). Caller ID usually passes through.
- **Loop guard:** escalation goes to a separate number (backup tech, or Joe's cell with forwarding off). Inbound calls showing our own caller ID are dropped.
- **Runtime:** cascaded streaming STT (Deepgram-class) → deterministic safety matcher → small LLM with prompt caching + the business card JSON + calendar tool → low-latency TTS (Cartesia/Aura-class). One runtime serves human mode, terse AI-caller mode and the MCP server.
- **Data:** Postgres business card (services, zips, verified "from" prices, windows, capacity config, verified claims with verified-on dates).
- **Billing log:** append-only chain of {call ID, SHA-256 of redacted transcript, calendar event ID, owner Confirm timestamp}. Phone numbers stored as HMAC with a per-business KMS key, because plain hashes are brute-forceable (trust-guardian).
- **Retention:** delete audio after 30 days; keep redacted transcripts; owner can export (trust-guardian).
- **Build estimate:** ~6 weeks, 2 engineers.
- **Cost per minute** (list-price estimates, untested):

| Item | $/min |
|---|---|
| Twilio inbound | ~0.01 |
| Streaming STT | ~0.01 |
| TTS | ~0.02-0.04 |
| Small LLM (cached) | ~0.01-0.02 |
| **Raw** | **~0.06-0.08** |
| **With hosting + retries** | **~0.12** |
| Speech-to-speech / premium voice | 0.25-0.35 (avoid) |

---

## 5. Business model (final per revenue-strategist, folding in others)

- **Free 14-day missed-call audit.** It covers the 10DLC wait, doubles as the acquisition channel (market-scout) and as a capacity check, and ends with "you'd have paid $X for Y new customers."
- **Growth plan:** $29/mo base (answering, repeat callers, emergency transfer) + **$12 per confirmed new-customer job**, capped at $99/mo.
- **Filter plan:** $25 per confirmed job above the owner's minimum job value, capped at $99/mo.
- **Plan assignment from the audit:** owner confirms <30% of requests → filter plan; >60% → growth plan.
- **Billing definition:** billable = **owner tapped Confirm** AND **caller is a new customer** (not in our own call logs) AND there is a recorded verbal yes + read-back. A missed confirm deadline = failed booking, not billable. revenue-strategist's dispute button was dropped in favour of opt-in Confirm (business-advocate, systems-architect).
- **Anti-gaming:** if >40% of a shop's confirmed jobs are tapped "regular", the shop moves to a flat $99 (business-advocate).
- **Referrals (phase 2):** buddy list only. Referrer gets a $4 *credit against base*, not cash. Receiving shop pays $12. The fee is disclosed to the caller.
- **Expansion (after SMS + written YES):** maintenance reminders (water-heater flush, HVAC tune-up) and review requests, charged at the same per-job fee outside the cap (revenue-strategist, gated by trust-guardian).
- **Unit economics** (revenue-strategist's estimates). The original model: a 2-truck shop has ~150 calls/mo, 20% missed = 30, × 3 min × ~$0.15 ≈ $14 voice + ~$3 SMS. Under final pricing our cost is ~$20/shop/mo; a quiet month with 2 new jobs = $53, 6 new jobs = $99. Gross margin 60-80%.
- **Benchmarks:** competitors charge $49-199/mo (Jobber $99 add-on, Rosie $49-149, Goodcall $59-199); Angi/HomeAdvisor leads cost ~$15-100 each (estimate).
- **CAC/payback:** paid SMB CAC is $150-300 (estimate). Target payback <4 months, which means blended ARPU ≥$60 by month 3. Cheap channels, all guesses: supply-house counter QR flyers (Ferguson, Winsupply), PHCC chapters, Facebook trade groups, the free audit. Lead lists: scrape Indeed/ZipRecruiter tech postings (hiring shops) and state-board new licensees (new shops).

**Lead's note:** the filter plan's base fee is ambiguous. revenue-strategist said a declining full shop "pays only the $29 base", but the final list prices the filter plan per job only. Decide before the pilot. Also, peak-season shops that refer 7-8 jobs pay $0 base, which works against the $60 ARPU gate.

---

## 6. Trust and compliance gates (trust-guardian, accepted by the room)

**Launch blockers**
1. AI disclosure + recording notice in every greeting (all-party consent states, e.g. CA, FL, PA, WA).
2. Per-shop 10DLC brand/campaign filed at signup. No shared number pool (carriers require one brand per number; Twilio error 30926).
3. Logged verbal consent before any outbound AI call (FCC Feb 2024 ruling: AI voice = "artificial" under TCPA). Otherwise a text (once 10DLC clears) or Joe calls back.
4. No outbound marketing without a written YES (reply-YES opt-in on the confirmation text; separate marketing campaign).
5. Ownership check: verified GBP manager + OTP to the listed number.
6. No raw or hashed contact upload. Repeats come only from our call logs + logged "regular" taps.
7. Verified claims only: license checked against the state board + insurance cert. Prices are the owner's own "from" figures, labelled as estimates. Same rule for anything pushed to GBP/schema.org.
8. Hang-up text (after 10DLC only): exactly one informational text with STOP; skip landlines and blocklisted numbers; no drip. **Legal review before launch** (Florida/Oklahoma mini-TCPAs).
9. AI/MCP callers: input untrusted; cannot change prices, apply discounts or read other customers' data.
10. GBP writeback (phase 2) only as an owner-approved diff, never auto-published.
11. Referrals: disclose the fee to the caller (FTC material connection); partners license-verified; rank on published criteria only, no bidding; log every referral and the reason.

**Pause/kill triggers:** any missed safety-script trigger on a gas/CO/sparks call; STOP or complaint rate >2% on texts; any unverified price/license claim found in transcripts. 10% of transcripts sampled weekly.

---

## 7. Key debates

| Debate | Positions | Resolution |
|---|---|---|
| Consumer front door vs supply layer | Brief: consumer app + router. market-scout: the incumbents ship this already, be the supply layer. consumer-voice: no app, the front door is the existing phone number. | **Supply layer via phone.** Consumer app dropped. |
| AI-channel (ChatGPT/MCP) as moat | market-scout: our only difference. devils-advocate: no evidence of plumber demand there; aggregators win surfacing. business-advocate: owners won't pay for a channel they can't see. | market-scout **conceded**: Angi/Thumbtack already own it. MCP stays a free, measured side output (systems-architect). |
| Ask for Me: threat or hook | devils-advocate: Google's agent calls, so we're just a receptionist, and Google will eventually skip calls via GBP data. consumer-voice/business-advocate: answering AI callers well *is* the channel. | Partial concession (devils-advocate): table stakes, not moat. Used as a 12-18-month **timing hook** and for GBP-as-input. Source is secondary (see §11). |
| SMS on day 0 | systems-architect: shared verified pool. trust-guardian: carriers forbid it; one bad shop kills everyone. | **Voice-only day 0**, per-shop 10DLC filed at signup. systems-architect accepted. |
| Pricing model | business-advocate: per booked job. revenue-strategist: $8/job + $19 floor → later $29 + $12/new job. devils-advocate: counterfactual leak (regulars). | **$29 + $12 per confirmed new-customer job, cap $99**; filter plan $25. |
| Billing proof | revenue-strategist: verbal yes + calendar + dispute button. business-advocate/systems-architect: owner Confirm. | **Owner-confirmed** opt-in; dispute button dropped. |
| Calendar truth | devils-advocate: solo schedules live in heads; hard slots cause double-bookings. | Requested window + confirm + timeout state machine (consumer-voice added the customer-facing clock). |
| Repeat-customer detection | consumer-voice: greet by name; hash contacts on device. business-advocate: day-0 hashed contact freeze. trust-guardian: phone hashes reverse in minutes; name greeting leaks PII. | No contact upload. Call-log repeats + a "regular" tap with the 40% flat-$99 rule. **Dissent:** devils-advocate wanted repeats from the call log *only* (no tap). |
| Leads vs capacity | devils-advocate: many shops are short on hands, not leads (ServiceTitan survey ~53%). | Two plans (growth/filter) + capacity config; the audit sorts shops. |
| Referral network | consumer-voice: open network refers to verified shops with openings. business-advocate: owners won't send callers to strangers. devils-advocate: needs density; $12 on referrals makes us Angi. | **Buddy list**, opt-in, disclosed fee, $4 credit. Phase 2 only. |
| Pilot shape | devils-advocate: 20 shops. consumer-voice: one zip cluster, referrals need neighbours. revenue-strategist: 30+ shops in one cluster. | One dense cluster. **Count unresolved** (20 vs 30+). |
| Launch metro | market-scout: Phoenix, DFW runner-up. | **Unresolved**: devils-advocate never answered. |
| Outbound fallback on hold timeout | systems-architect: fallback call. trust-guardian: needs prior consent. | Ask on the call and log it; otherwise text (post-10DLC) or Joe calls. |

---

## 8. Pilot design and kill criteria

- **Shape:** one zip cluster in Phoenix (pending); plumbing + HVAC; 20 shops (devils-advocate) to 30+ (revenue-strategist). 14-day free audit, then paid.
- **Kill / pivot thresholds:**

| Metric | Threshold | Owner |
|---|---|---|
| Owner-confirmed share of new-customer requests | **≥50%**, else kill | devils-advocate |
| Audit → paid conversion | **≥30%** of shops, else kill | devils-advocate |
| Blended ARPU by month 3 | **≥$60/mo**, else CAC payback fails | revenue-strategist |
| Caller outcome rate (confirmed/rescheduled/released on time) | **>90%** target | consumer-voice |
| Referral acceptance among declined callers | **>25%** → marketplace is real; else stay a receptionist | consumer-voice |
| Safety / STOP-complaint / unverified-claim gates | any safety miss; >2% STOP/complaint; any unverified claim → pause | trust-guardian |

- **Also log from day 0:** AI-caller share of calls (market-scout, for the deck; devils-advocate's >2% evidence), channel tag per job, repeat-caller rate on missed calls (devils-advocate's counterfactual), hang-ups in the first 5s, "regular" tap rate.
- devils-advocate would revise the capacity critique if owners confirm **>60%** of new-customer requests.

---

## 9. 30/60/90-day roadmap

**Lead's note:** the room gave a ~6-week, 2-engineer build and a 14-day audit but no calendar. The sequencing below is mine, built from those numbers.

- **Days 0-30:** File our own-brand 10DLC campaign for owner job-card texts immediately, because it is on the critical path. Legal review of TCPA/recording scripts. Build telephony + forward onboarding + safety layer + runtime + business card + GBP read. Confirm the Phoenix vs DFW choice. Build the AZ ROC license lookup and the lead-list scrapers. Start recruiting the cluster (supply houses, PHCC, Facebook groups).
- **Days 31-60:** Finish the build (week 6): confirm state machine, job-card page, billing log, AI-caller terse mode, MCP side output. Onboard the first cohort into the 14-day audit, filing per-shop 10DLC at signup. Weekly 10% transcript sampling.
- **Days 61-90:** Audits end → convert to growth/filter plans; measure confirm rate, conversion, outcome rate. Turn on customer SMS as brands clear. Read the kill criteria. If the cluster has the density, turn on a buddy-list referral test.

**Lead's note:** building from Dec 11 means the first audits land around late Jan/Feb. Most of the Phoenix HVAC slow season and the burst-pipe peak will have passed, so the timing argument for Phoenix weakens. The month-3 ARPU gate will need ~3 months of paid data on top of this 90-day window.

---

## 10. Lead's notes (other)

- The day-0 product is "voice only", but the owner job card is a text. That depends on *our* 10DLC campaign clearing (business-advocate), which can take 2-4 weeks (systems-architect). If it is not cleared at pilot start, owners need a fallback (the whisper call, or a web page link sent some other way).
- The moat is thin by the room's own account: a customer list plus a business card kept true across phone, GBP and AI callers, plus phase-2 density. Execution speed in one metro matters more than features.

---

## 11. Open questions / things to verify

**Claims resting on vendor, secondary or unverified sources**
- Google Ask for Me expanded to home repair nationwide (I/O May 2026). Secondary only (JobNimbus, SEJ), not confirmed on Google's page. **The pitch hook depends on this.**
- Booksy-in-ChatGPT and ChatGPT local listing claims (Booksy blog, Localogy); Google AI Mode bookings (Google blog).
- Angi's ChatGPT app / Sponsored Agent pilot / Gemini, and Thumbtack in ChatGPT/Claude: company press releases.
- Avoca $125M+ at $1B, $1-3K/mo; Rosie/Goodcall/Jobber/Allo/Numa/Marlie pricing: review blogs and vendor pages, approximate.
- 14-27% unanswered calls (CallRail, Invoca): vendors.
- AI hang-up rates of 22-31% (AnswerConnect/OnePoll, Answering Service Care): sellers of human answering, biased. Upfirst's ~20% fewer hang-ups with disclosure: vendor. Webex call-vs-messaging survey. Zipwhip/TextRequest texting surveys: vendors.
- ServiceTitan 2026 survey (~53% cite the labor shortage): vendor.
- 10DLC review times (Twilio quickstart; Telphi Jun 2026).

**Unverified technical / ops assumptions**
- GBP v4 API ServiceList write with prices: from systems-architect's memory; 2026 limits and access gating unchecked.
- Arizona ROC data/API access unchecked; other state boards (CA CSLB, TX TDLR) unchecked.
- Cost per minute ($0.12 all-in) comes from list prices and is untested.
- Reliability of AI-caller detection beyond disclosed callers.
- Carrier forward codes across carriers and landlines; whether caller ID passes through reliably.

**Business estimates (team guesses)**
- 150 calls/mo per 2-truck shop, 20% missed, 40% book; ~$400 average ticket; Angi $15-100/lead; local-SEO spend $100-300/mo; CAC $150-300; ~30 shops for density; Ask for Me window of 12-18 months.

**Open decisions**
- Phoenix vs DFW. Pilot size of 20 vs 30+. Filter-plan base fee. Whether to keep the "regular" tap (devils-advocate's dissent). Whether $12 on referred jobs makes us "Angi" (devils-advocate).
