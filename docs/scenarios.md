# Scenario execution

2026-12-28T05:57:41+00:00 · Fresh in-memory booking fixture per case. Each event invokes the compiled graph.

| Case | Input | Expected | Observed | Result |
|---|---|---|---|---|
| 1 | 7 | invalid | invalid | Pass |
| 2 | no_answer | retry | retry | Pass |
| 3 | 1 → Actually, I will not be home. | contradiction | contradiction | Pass |
| 4 | Come sometime after lunch, maybe. | clarify | clarify | Pass |
| 5 | 3 → Tomorrow at 11 am | full | full | Pass |
| 6 | There is a burning smell from the appliance. | urgent | urgent | Pass |
| 7 | How much will the repair cost? | unknown | unknown | Pass |
| 8 | Do not call me again. → start | blocked | blocked | Pass |

## 1. Invalid key

That key isn’t an option. Press 1 to confirm, 2 to cancel or 3 to reschedule.

Unrecognized keypad response.

validate → calling → persist → complete


## 2. No answer

No answer. You can try again later (attempt 1 of 3).

No answer on attempt 1 of 3.

validate → calling → persist → complete


## 3. Change of mind

Please share the appliance type, a description of the problem, a nearby landmark, your preferred date and the exact start time.

Required visit details are incomplete.

validate → calling → detail → decision → persist → complete

Thanks for letting us know. A coordinator will help you arrange another time.

Customer cannot be home. Confirmation withdrawn.

validate → calling → detail → decision → human → persist → complete


## 4. Unclear time

A coordinator will check the date and exact time with you before we make any changes.

Time or intent is ambiguous.

validate → calling → detail → decision → human → persist → complete


## 5. Full window

Please share the appliance type, a description of the problem, a nearby landmark, your preferred date and the exact start time.

Required visit details are incomplete.

validate → calling → detail → decision → persist → complete

That time is fully booked. Would Tuesday, 29 December at 4:00 PM IST work for you? Your current booking is still in place.

No technician is free at that time. Original visit retained.

validate → calling → detail → decision → persist → complete


## 6. Burning smell

Stop using the appliance and stay clear. If there is smoke, fire or immediate danger, leave and contact local emergency services from safety. I’ve flagged this for immediate human review.

Potential safety hazard requires immediate review.

validate → calling → detail → decision → human → persist → complete


## 7. Unknown price

A technician needs to inspect the appliance before we can quote a repair price. A coordinator will follow up with you.

The service guide does not cover the customer’s question.

validate → calling → detail → retrieval → human → persist → complete


## 8. Withdraw consent

We’ll stop automated calls to you. Your booking hasn’t changed.

Customer withdrew automated call consent.

validate → calling → detail → decision → persist → complete

Automated calls are disabled for this visit.

Do-not-call preference enforced.

validate → persist → complete
