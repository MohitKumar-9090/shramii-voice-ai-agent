# Scenario execution

2026-12-28T05:34:46+00:00 · Fresh in-memory booking fixture per case. Each event invokes the compiled graph.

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

Invalid key. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.

Unrecognized keypad response.

validate → calling → persist → complete


## 2. No answer

No answer. Retry later.

No answer on attempt 1 of 3.

validate → calling → persist → complete


## 3. Change of mind

Please share your appliance type, fault, nearby landmark, date, exact start time (09:00, 11:00, 14:00 or 16:00 IST).

Required visit details are incomplete.

validate → calling → detail → decision → persist → complete

I won’t confirm this visit. A coordinator will review the change.

Customer cannot be home. Confirmation withdrawn.

validate → calling → detail → decision → human → persist → complete


## 4. Unclear time

Please specify a date and exact time. A coordinator will review the request.

Time or intent is ambiguous.

validate → calling → detail → decision → human → persist → complete


## 5. Full window

Please share your appliance type, fault, nearby landmark, date, exact start time (09:00, 11:00, 14:00 or 16:00 IST).

Required visit details are incomplete.

validate → calling → detail → decision → persist → complete

That slot is unavailable. Try 2026-12-29 16:00 IST.

No technician is free at that time. Original visit retained.

validate → calling → detail → decision → persist → complete


## 6. Burning smell

Stop using the appliance and stay clear. If there is smoke, fire or immediate danger, leave and contact local emergency services from safety. I’ve flagged this for immediate human review.

Potential safety hazard requires immediate review.

validate → calling → detail → decision → human → persist → complete


## 7. Unknown price

I don’t have a verified answer. A coordinator will follow up.

No verified answer in the service guide.

validate → calling → detail → retrieval → human → persist → complete


## 8. Withdraw consent

Automated calls are disabled. Your booking is unchanged.

Customer withdrew automated call consent.

validate → calling → detail → decision → persist → complete

Automated calls are disabled for this visit.

Do-not-call preference enforced.

validate → persist → complete
