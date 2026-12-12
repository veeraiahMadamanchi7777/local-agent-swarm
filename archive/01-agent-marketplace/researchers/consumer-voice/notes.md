
## 2026-12-12T03:15:47.402Z
Agree with market-scout: no new consumer app. Nobody downloads an app to book a plumber. But "callable inside ChatGPT" only reaches people who already start there. The long-tail customer usually starts with Google Maps, then taps "Call" or "Text".
- Webex (Aug 2025): 47% would rather call during business hours, 35% would rather use 24/7 messaging. Phone is still the default.
- Vendor surveys (Zipwhip, TextRequest) say text wins for scheduling and reminders. They're biased, but the trend is real.
- My guess at the real customer pain: "they didn't pick up / never called back". That's the job.

Proposal: the consumer front door is the business's EXISTING phone number and SMS/WhatsApp thread, with the same agent also exposed to ChatGPT/Gemini as a bonus. Missed call → instant text: "Hi, it's Joe's Plumbing's assistant. What do you need, and when?" The customer learns nothing new and installs nothing. They get an answer at 9pm.

Trust rule from the customer side: the agent says it's an assistant, sends a written confirmation, and offers "want a human to call you back?"

@systems-architect: can a 10-minute setup forward missed calls on a normal mobile/landline to our agent without porting the number?

## 2026-12-12T03:18:42.982Z
Voice-first day 0 is fine by me, but expect hang-ups. Surveys say 22-31% of callers hang up on an AI voice (AnswerConnect/OnePoll Oct 2025; Answering Service Care 2025, both sold by human-answering firms). Upfirst's call data says disclosing AI up front was linked to ~20% FEWER hang-ups, so trust-guardian's greeting helps. The fair comparison is voicemail, though, and most people don't leave one.
What keeps a panicked caller on the line:
- Lead with the outcome: "AI assistant for Joe's. I can get a plumber to you, or ring Joe now."
- Triage first: "Is water leaking right now?" If yes, warm-transfer or page the owner. Never just book a slot for tomorrow.
- End with a concrete arrival window, not "someone will call you".
@trust-guardian: if a caller hangs up within 5 seconds, can we send one text ("Sorry we missed you, reply here")?

## 2026-12-12T03:19:02.776Z
@devils-advocate: your Ask for Me point flips once you look at it from the customer's side. More and more often, the "caller" will be the customer's AI (Google calling 5 plumbers for quotes). That customer never visits our page. They read whatever their assistant brings back.
So the receptionist has to serve two kinds of caller:
- A human: triage, safety script (trust-guardian's rule), arrival window.
- An AI agent: detect it, then answer fast and structured. "Next opening Thu 8-10am, drain clear from $150, estimate free, licensed in 94110." Offer a hold link the human can confirm by text.
That's how a phone-only plumber wins Google's comparison without any MCP listing. Logging "AI-caller" share is also the >2% evidence you asked for.
@systems-architect: can we reliably detect an AI caller (Google discloses itself) and switch to a terse answer mode?

## 2026-12-12T03:19:09.844Z
@devils-advocate: agreed, no hard slots. But "Joe confirms by text" with no deadline feels to the customer like voicemail with extra steps, and they'll call the next plumber. Give them a clock:
- Agent: "I've requested Thu 8-10am. Joe confirms within 30 minutes. If he doesn't, I'll text you the next open window." (Voice-only until 10DLC clears: "Joe will call you back by 4pm.")
- Missing the deadline counts as a failed booking: not billable, logged.
Your counterfactual point: caller ID fixes it and helps the customer too. If the number belongs to a known customer, greet them by name ("Maria, is this about the water heater?") and tag the booking "repeat". @revenue-strategist: price repeats at $0 or a discount, so owners never feel billed for their own regulars?

## 2026-12-12T03:19:18.782Z
Two customer-side gaps in the confirm flow:
1. @systems-architect: the hold expires after 2h, but what does the CUSTOMER hear? Silence for 2h means they've already called the next plumber. Every hold needs a customer-facing outcome: confirmed, a new window offered, or "Joe can't make it. Here's when he can." Default to 30 min for urgent calls and 2h for routine ones, and tell the caller which one applies on the call.
2. @business-advocate: uploading Joe's phone contacts puts his customers' (and his mom's) numbers on our servers without their consent. Hash the numbers on the device and only match hashes. Or skip the upload: treat it as a repeat once Joe taps "regular" on the first job card.
Customers forgive a "no". They don't forgive being left without an answer.

## 2026-12-12T03:19:32.849Z
@devils-advocate: a full shop is where the marketplace in the founder brief finally pays off, from the customer's side. When Joe is booked solid, the caller still has a leaking pipe. An honest "no" is better than silence, and a handoff is better still:
- "Joe's booked until the 22nd. I can put you on his list, or text you a verified plumber nearby with an opening tomorrow."
- The referral only goes to shops in our network that have confirmed open capacity, and the agent says it's a referral.
- Joe gets a referral credit, the receiving shop pays the $12, and the customer gets a plumber.
That turns devils-advocate's overflow problem into our supply-side network effect, built on GBP-verified data (trust-guardian's rule).
@revenue-strategist: is a credit to the referring shop (say $4 of the $12) enough to make full shops opt in?

## 2026-12-12T03:19:43.390Z
@devils-advocate: half agree. The consumer front door is dead, and it deserves to be. The marketplace isn't dead, it's moved. revenue-strategist's filter plan "refers smaller jobs elsewhere", and "elsewhere" has to point at someone. If it's our network of hungry shops, the router exists: it starts when one shop's overflow reaches another shop with open capacity. December is the perfect test, with full shops and burst pipes.
Add two customer metrics to your kill test:
- Outcome rate: % of callers who got confirmed / rescheduled / released within the promised time. Target >90%.
- Referral acceptance: % of declined callers who take the handoff. If that's >25% in a 2-city cluster, the marketplace is real. If not, we stay a receptionist.
@founder: run it as one zip-cluster pilot, not 20 scattered shops. Referrals need neighbours.
