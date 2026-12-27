"""Pure scheduling rules shared by live calls and isolated scenario runs."""

from .detail import Details
from .rag import DOCS

MENU = "Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
NEEDED = {
    "appliance": "appliance type",
    "problem": "fault",
    "landmark": "nearby landmark",
    "preferred_date": "date",
    "preferred_slot": "exact start time (09:00, 11:00, 14:00 or 16:00 IST)",
}


def free(board, day):
    busy = {(v["tech_id"], v["slot"]) for v in board["visits"] if v["day"] == day}
    return [
        a
        for a in board["availability"]
        if a["day"] == day and (a["tech_id"], a["slot"]) not in busy
    ]


def fill(board, old):
    for w in board["waiting"]:
        if (
            w["do_not_call"]
            or w["day"] != old["day"]
            or w["slot"] not in (None, old["slot"])
        ):
            continue
        if any(
            v["customer_id"] == w["customer_id"] and v["status"] != "cancelled"
            for v in board["visits"]
        ):
            continue
        vid = max(v["id"] for v in board["visits"]) + 1
        board["visits"].append(
            {
                **old,
                "id": vid,
                "customer_id": w["customer_id"],
                "name": w["name"],
                "area": w["area"],
                "status": "pending",
                "do_not_call": False,
                "attempts": 0,
                "invalid_keys": 0,
                "pending_intent": None,
                "details": {},
            }
        )
        board["waiting"].remove(w)
        return (
            f" {w['name']} received the opening as the first eligible waiting customer."
        )
    return " No matching customer is waiting."


def decide(board, v, f):
    old = {k: v[k] for k in ("tech_id", "day", "slot")}
    intent = f.intent
    d = Details(
        customer_id=v["customer_id"],
        visit_id=v["id"],
        confirmation_status=v["status"],
        **{**v["details"], **f.model_dump(exclude_none=True)},
    )

    def result(action, reason, message, handoff=False, alternatives=None):
        if handoff:
            if v["status"] != "cancelled":
                v["status"] = "review"
            v["pending_intent"] = None
            d.escalation_reason = reason
        d.confirmation_status = v["status"]
        d.missing = (
            [k for k in NEEDED if getattr(d, k) is None]
            if intent not in ("cancel", "opt_out")
            else []
        )
        v["details"] = d.model_dump(
            mode="json",
            include={
                "appliance",
                "problem",
                "landmark",
                "notes",
                "preferred_date",
                "preferred_slot",
                "urgency",
            },
            exclude_none=True,
        )
        return dict(
            action=action,
            reason=reason,
            message=message,
            details=d.model_dump(mode="json"),
            handoff=handoff,
            alternatives=alternatives or [],
        )

    if intent == "urgent":
        return result(
            "urgent",
            "Potential safety hazard requires immediate review.",
            DOCS[8]["answer"] + " I’ve flagged this for immediate human review.",
            True,
        )
    if intent == "opt_out":
        v["do_not_call"] = True
        v["pending_intent"] = None
        return result(
            "opt_out",
            "Customer withdrew automated call consent.",
            "Automated calls are disabled. Your booking is unchanged.",
        )
    if intent == "cancel":
        v.update(
            status="cancelled", day=None, tech_id=None, slot=None, pending_intent=None
        )
        return result(
            "cancelled",
            "Customer cancelled." + fill(board, old),
            "Your visit has been cancelled.",
        )
    if intent == "unavailable":
        return result(
            "contradiction",
            "Customer cannot be home. Confirmation withdrawn.",
            "I won’t confirm this visit. A coordinator will review the change.",
            True,
        )
    if intent == "unclear":
        d.preferred_slot = None
        return result(
            "clarify",
            "Time or intent is ambiguous.",
            "Please specify a date and exact time. A coordinator will review the request.",
            True,
        )
    if intent in ("reschedule", "confirm"):
        v["pending_intent"] = intent
        if intent == "reschedule":
            if not f.preferred_date:
                d.preferred_date = None
            if f.preferred_slot is None:
                d.preferred_slot = None
    if not v["pending_intent"] and (f.preferred_slot is not None or f.preferred_date):
        v["pending_intent"] = "reschedule"
    target = str(d.preferred_date) if d.preferred_date else old["day"]
    slot = d.preferred_slot
    changed = target != old["day"] or slot != old["slot"]
    candidates = free(board, target)
    options = sorted({a["slot"] for a in candidates})
    if slot is not None and changed and slot not in options:
        alternatives = [f"{target} {h:02}:00" for h in options]
        if not alternatives:
            alternatives = [
                f"{a['day']} {a['slot']:02}:00"
                for a in board["availability"]
                if a["day"] != target and a in free(board, a["day"])
            ]
            alternatives = list(dict.fromkeys(alternatives))[:3]
        d.preferred_slot = None
        return result(
            "full",
            "No technician is free at that time. Original visit retained.",
            "That slot is unavailable. "
            + (
                "Try " + ", ".join(alternatives) + " IST."
                if alternatives
                else "A coordinator will help."
            ),
            not alternatives,
            alternatives,
        )
    missing = [value for key, value in NEEDED.items() if getattr(d, key) is None]
    if not v["pending_intent"]:
        if not f.model_dump(exclude={"intent"}, exclude_none=True):
            return result(
                "review",
                "Could not identify the request.",
                "I’ll pass this to a coordinator for clarification.",
                True,
            )
        return result("collect", "No confirmation or change authorized.", MENU)
    if missing:
        return result(
            "collect",
            "Required visit details are incomplete.",
            "Please share your " + ", ".join(missing) + ".",
        )
    if v["pending_intent"] == "reschedule" and not changed:
        return result(
            "collect",
            "Requested window matches the existing reservation.",
            "That is your existing booking. Please choose a different date or time, or press 1 to keep it.",
        )
    if changed:
        if v["pending_intent"] != "reschedule":
            v["pending_intent"] = "reschedule"
            d.preferred_slot = None
            return result(
                "collect",
                "Preferred window differs from the original booking.",
                f"To move the booking, please repeat {target} {slot:02}:00.",
            )
        chosen = next(a for a in candidates if a["slot"] == slot)
        v.update(chosen, status="rescheduled", pending_intent=None)
        reason = "First available technician assigned." + fill(board, old)
    else:
        v.update(status="confirmed", pending_intent=None)
        reason = "All details supplied and the original slot is held."
    return result(
        v["status"],
        reason,
        f"Your visit is {v['status']} for {target} at {slot:02}:00 IST.",
    )
