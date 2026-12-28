"""Pure scheduling rules shared by live calls and isolated scenario runs."""

from .calling import MENU
from .rag import SAFETY
from .schemas import Board, Details, Facts, Visit, Window

NEEDED = {
    "appliance": "appliance type",
    "problem": "fault",
    "landmark": "nearby landmark",
    "preferred_date": "date",
    "preferred_slot": "exact start time (09:00, 11:00, 14:00 or 16:00 IST)",
}


def free(board: Board, day: str | None = None) -> list[Window]:
    occupied = {
        (visit["tech_id"], visit["day"], visit["slot"]) for visit in board["visits"]
    }
    return [
        a
        for a in board["availability"]
        if (day is None or a["day"] == day)
        and (a["tech_id"], a["day"], a["slot"]) not in occupied
    ]


def fill(board: Board, old: Window) -> str:
    for waiting in board["waiting"]:
        if (
            waiting["do_not_call"]
            or waiting["day"] != old["day"]
            or waiting["slot"] not in (None, old["slot"])
        ):
            continue
        if any(
            visit["customer_id"] == waiting["customer_id"]
            and visit["status"] != "cancelled"
            for visit in board["visits"]
        ):
            continue
        vid = max(visit["id"] for visit in board["visits"]) + 1
        board["visits"].append(
            {
                **old,
                "id": vid,
                "customer_id": waiting["customer_id"],
                "name": waiting["name"],
                "area": waiting["area"],
                "status": "pending",
                "do_not_call": False,
                "attempts": 0,
                "invalid_keys": 0,
                "pending_intent": None,
                "details": {},
            }
        )
        board["waiting"].remove(waiting)
        return f" {waiting['name']} received the opening as the first eligible waiting customer."
    return " No matching customer is waiting."


def alternatives(board: Board, target: str) -> list[str]:
    available = free(board)
    same_day = [window for window in available if window["day"] == target]
    choices = [f"{a['day']} {a['slot']:02}:00" for a in same_day or available]
    return list(dict.fromkeys(choices))[:3]


def decide(board: Board, visit: Visit, facts: Facts) -> dict:
    old = {k: visit[k] for k in ("tech_id", "day", "slot")}
    intent = facts.intent
    details = Details(
        customer_id=visit["customer_id"],
        visit_id=visit["id"],
        confirmation_status=visit["status"],
        **{**visit["details"], **facts.model_dump(exclude_none=True)},
    )

    def result(
        action: str,
        reason: str,
        message: str,
        handoff: bool = False,
        alternatives: list[str] | None = None,
    ) -> dict:
        if handoff:
            details.escalation_reason = reason
        details.confirmation_status = visit["status"]
        details.missing = (
            [k for k in NEEDED if getattr(details, k) is None]
            if intent not in ("cancel", "opt_out")
            else []
        )
        visit["details"] = details.model_dump(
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
        return {
            "action": action,
            "reason": reason,
            "message": message,
            "details": details.model_dump(mode="json"),
            "handoff": handoff,
            "alternatives": alternatives or [],
        }

    if intent == "urgent":
        return result(
            "urgent",
            "Potential safety hazard requires immediate review.",
            SAFETY["answer"] + " I’ve flagged this for immediate human review.",
            True,
        )
    if intent == "opt_out":
        visit["do_not_call"] = True
        visit["pending_intent"] = None
        return result(
            "opt_out",
            "Customer withdrew automated call consent.",
            "Automated calls are disabled. Your booking is unchanged.",
        )
    if intent == "cancel":
        visit.update(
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
        details.preferred_slot = None
        return result(
            "clarify",
            "Time or intent is ambiguous.",
            "Please specify a date and exact time. A coordinator will review the request.",
            True,
        )
    if intent in ("reschedule", "confirm"):
        visit["pending_intent"] = intent
        if intent == "reschedule":
            if not facts.preferred_date:
                details.preferred_date = None
            if facts.preferred_slot is None:
                details.preferred_slot = None

    target = str(details.preferred_date) if details.preferred_date else old["day"]
    slot = details.preferred_slot
    changed = target != old["day"] or slot != old["slot"]
    candidates = free(board, target)
    chosen = next((a for a in candidates if a["slot"] == slot), None)
    if slot is not None and changed and not chosen:
        choices = alternatives(board, target)
        details.preferred_slot = None
        return result(
            "full",
            "No technician is free at that time. Original visit retained.",
            "That slot is unavailable. "
            + (
                "Try " + ", ".join(choices) + " IST."
                if choices
                else "A coordinator will help."
            ),
            not choices,
            choices,
        )
    missing = [value for key, value in NEEDED.items() if getattr(details, key) is None]
    if not visit["pending_intent"]:
        if not facts.model_dump(exclude={"intent"}, exclude_none=True):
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
    if visit["pending_intent"] == "reschedule" and not changed:
        return result(
            "collect",
            "Requested window matches the existing reservation.",
            "That is your existing booking. Please choose a different date or time, or press 1 to keep it.",
        )
    if changed:
        if visit["pending_intent"] != "reschedule":
            visit["pending_intent"] = "reschedule"
            details.preferred_slot = None
            return result(
                "collect",
                "Preferred window differs from the original booking.",
                f"To move the booking, please repeat {target} {slot:02}:00.",
            )
        assert chosen is not None
        visit.update(chosen, status="rescheduled", pending_intent=None)
        reason = "First available technician assigned." + fill(board, old)
    else:
        visit.update(status="confirmed", pending_intent=None)
        reason = "All details supplied and the original slot is held."
    return result(
        visit["status"],
        reason,
        f"Your visit is {visit['status']} for {target} at {slot:02}:00 IST.",
    )
