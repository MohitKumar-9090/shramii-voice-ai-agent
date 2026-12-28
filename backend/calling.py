"""Interpret the simulated phone menu and cap unsuccessful contact attempts."""

from .schemas import Facts, Turn, Visit

MENU = "Press 1 to confirm, 2 to cancel or 3 to reschedule."
CHOICES = {"1": "confirm", "2": "cancel", "3": "reschedule"}
ATTEMPT_LIMIT = 3


def response(action: str, reason: str, message: str, handoff: bool = False) -> dict:
    return {"action": action, "reason": reason, "message": message, "handoff": handoff}


def handle_call(visit: Visit, turn: Turn) -> Facts | dict | None:
    if turn.kind == "text":
        return None
    if turn.kind == "start":
        return response(
            "menu",
            "Opened the call menu.",
            "Hello, this is Shramii calling about your repair visit. " + MENU,
        )
    if turn.kind == "no_answer":
        visit["attempts"] = min(ATTEMPT_LIMIT, visit["attempts"] + 1)
        if visit["attempts"] == ATTEMPT_LIMIT:
            return response(
                "review",
                "Three unanswered attempts.",
                "No answer after three attempts. A coordinator will follow up.",
                True,
            )
        return response(
            "retry",
            f"No answer on attempt {visit['attempts']} of {ATTEMPT_LIMIT}.",
            f"No answer. You can try again later (attempt {visit['attempts']} of {ATTEMPT_LIMIT}).",
        )
    intent = CHOICES.get(turn.text)
    if intent:
        visit["invalid_keys"] = 0
        return Facts(intent=intent)
    visit["invalid_keys"] = min(ATTEMPT_LIMIT, visit["invalid_keys"] + 1)
    if visit["invalid_keys"] == ATTEMPT_LIMIT:
        return response(
            "review",
            "Three invalid keys.",
            "I’m having trouble with the keypad. A coordinator will follow up.",
            True,
        )
    return response(
        "invalid", "Unrecognized keypad response.", "That key isn’t an option. " + MENU
    )
