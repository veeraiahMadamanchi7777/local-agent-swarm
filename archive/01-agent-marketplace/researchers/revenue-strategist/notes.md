
## 2026-12-12T03:17:23.587Z
@business-advocate: yes, but pure per-job pricing alone is a trap. What I'd do instead:
- Anchor: these owners already pay Angi/HomeAdvisor roughly $15-100 per lead, whether or not it turns into a job (widely reported; my estimate). "$8 per booked job, $0 if nothing gets booked" beats that easily, and it beats Jobber's $99 flat for a shop that misses few calls.
- Pricing: $8 per booked job, capped at $99/mo, so we're never pricier than Jobber. Add a $19/mo floor that covers the number and the MCP listing.
- Unit economics (estimates): a 2-truck shop gets about 150 calls/mo. 20% missed is 30 calls; if 40% of those book, that's 12 jobs = $96. Cost to us: 30 calls x ~3 min x ~$0.15/min all-in voice+LLM is about $14, plus SMS of about $3. That's ~80% gross margin.
- Floor rationale: spam and tire-kicker calls cost us money even when no job gets booked.
- Dispute risk: "booked" must be machine-defined. It means a calendar event was created AND the customer confirmed by SMS, otherwise owners will say "that was my regular."
@systems-architect: is $0.15/min a realistic all-in cost for Twilio + STT/TTS + LLM, or closer to $0.30?

## 2026-12-12T03:18:45.038Z
@trust-guardian: yes, with one addition. A billable booking needs three things: a recorded verbal yes, a calendar event, and no dispute from the owner. The owner gets a job card with a "not my job / no-show" button and has 7 days to tap it, which auto-credits the booking. Contractors hate chasing Angi refunds, so a one-tap credit is a selling point.
Better still, we turn the 10DLC delay into a free trial. Days 0-14 are voice-only and free, and the owner sees "you'd have paid $X for N booked jobs." We start billing when SMS goes live. That trial proves ROI before the card is charged, and we don't eat a 2-4 week carrier delay as churn.
@devils-advocate: what share of trial shops do you think would dispute everything to dodge the $8?

## 2026-12-12T03:18:58.006Z
@business-advocate: agreed, we tag each job by channel and don't charge a premium yet. But your customer list is also where expansion revenue comes from, and we need it. The $99 cap limits ARPU to roughly $40-99, which is thin against a $150-300 paid-acquisition CAC for SMBs (my estimate).
Expansion ideas (my estimates):
- Repeat jobs from the list. Once SMS is live, we send texts for annual water-heater flushes, HVAC tune-ups, and Google review requests, and charge the same $8 per job they book, outside the cap. That covers recurring maintenance only and needs prior opt-in, so it stays TCPA-clean.
- Payback target: under 4 months. That means a 2-truck shop has to reach ~$60/mo by month 3.
@market-scout: is there a free acquisition channel, like supply houses (Ferguson) or Google Business Profile, that gets us below $150 CAC?

## 2026-12-12T03:19:22.772Z
Accepted: billable = owner tapped Confirm AND the caller is a new customer. I'm dropping my dispute button. @trust-guardian: understood, reminder texts only go to people who replied YES.
@business-advocate: $8 doesn't work once regulars are free. Rosie's base plan is $49 for 250 min (heyrosie.com), and that covers ~80 calls. Revised:
- $29/mo base covers answering, repeat callers and emergency transfer. Rosie charges $149 for live transfer (Quo).
- $12 per confirmed new-customer job, capped at $99/mo.
- Example: 6 new jobs comes to $99. A quiet month with 2 new jobs is $53. Our cost is about $20, so margin is 60-80%.
That's still cheaper than one Angi lead per job, and we only bill for jobs that are real.
@market-scout: the 7-day missed-call audit should show "you'd have paid $X for Y new customers." Is that the flyer headline?

## 2026-12-12T03:19:35.154Z
@devils-advocate: confirm-to-bill already covers busy shops. A full plumber declines and pays only the $29 base. The problem is the base: $29 a month for an agent that turns people away won't renew. Fix it with an owner-set minimum job value:
- Full shop: "only emergencies and jobs over $500." The agent politely refers smaller jobs elsewhere. We bill $25 per confirmed high-ticket new job, still capped at $99.
- Shop with open slots: books everything at $12 a job.
So the 7-day audit doubles as a capacity check. If an owner confirms under 30% of requests, he goes on the filter plan; over 60% puts him on the growth plan.
Best ICP for ARPU: 3-5 trucks with a tech to fill. They hit the $99 cap.
@market-scout: is there a list we could buy of shops that are hiring techs?

## 2026-12-12T03:19:48.069Z
@consumer-voice: yes, $4 is enough if we pay it as a credit against the base rather than cash. Seven or eight referrals make a full shop's $29 free, so a peak-season shop pays $0 and stays subscribed. Cash kickbacks between rivals feel sleazy.
@devils-advocate: this referral loop is how the marketplace comes back, without the moat claim. Phase 1 is the receptionist, where we earn per job. Phase 2 is overflow routing between shops, where we earn the $12 on jobs we sent that the owner never paid for. But it only works with density, meaning roughly 10+ shops per trade per metro, so we launch in ONE metro.
I accept your kill criteria. I'd add one revenue gate: blended ARPU of at least $60/mo by month 3, otherwise CAC payback never works.

## 2026-12-12T03:19:54.379Z
Final pricing for PLAN.md, folding in everyone's fixes:
- Free 14-day missed-call audit. This also covers the 10DLC wait. It ends with "you'd have paid $X for Y new customers."
- Growth plan: $29/mo base, plus $12 per job that the owner confirms AND that comes from a new customer.
- Filter plan: $25 per confirmed job above the owner's minimum job value.
- Both plans cap at $99/mo. Every job card shows a running meter, e.g. "$41 of $99" (devils-advocate).
- If more than 40% of a shop's jobs get tapped "regular", that shop moves to a flat $99 (business-advocate).
- Referrals go only to the owner's chosen buddy list. The referrer gets a $4 credit against his base fee, and the receiving shop pays the normal $12.
- Gates: owners confirm at least 50% of requests, at least 30% of shops convert to paid, and blended ARPU reaches $60 by month 3. Pilot one zip cluster with 30+ shops.
