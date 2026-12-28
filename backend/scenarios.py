"""Reproducible graph scenarios with no live side effects."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .schemas import Board, Turn, Visit
from .workflow import run

CASES = [
    ("Invalid key", [("key", "7")], "invalid"),
    ("No answer", [("no_answer", "")], "retry"),
    (
        "Change of mind",
        [("key", "1"), ("text", "Actually, I will not be home.")],
        "contradiction",
    ),
    ("Unclear time", [("text", "Come sometime after lunch, maybe.")], "clarify"),
    ("Full window", [("key", "3"), ("text", "Tomorrow at 11 am")], "full"),
    (
        "Burning smell",
        [("text", "There is a burning smell from the appliance.")],
        "urgent",
    ),
    ("Unknown price", [("text", "How much will the repair cost?")], "unknown"),
    ("Withdraw consent", [("text", "Do not call me again."), ("start", "")], "blocked"),
]


def fixture() -> Board:
    day = (
        datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)
    ).isoformat()
    avail = [
        {"tech_id": t, "day": day, "slot": h}
        for h in [9, 11, 14, 16]
        for t in [1, 2, 3]
    ]
    visits = [
        dict(
            **a,
            id=i,
            customer_id=i,
            name=f"Example {i}",
            area="Test",
            status="pending",
            details={},
            pending_intent=None,
            do_not_call=False,
            invalid_keys=0,
            attempts=0,
        )
        for i, a in enumerate(avail[:10], 1)
    ]
    return Board(
        tomorrow=day,
        availability=avail,
        visits=visits,
        waiting=[],
        technicians=[{"id": t, "name": f"Technician {t}"} for t in (1, 2, 3)],
    )


def check_outcome(expected: str, visit: Visit, events: list[dict]) -> bool:
    final = events[-1]
    if final["action"] != expected:
        return False
    match expected:
        case "invalid":
            return "Press 1" in final["message"] and visit["invalid_keys"] == 1
        case "retry":
            return visit["attempts"] == 1
        case "contradiction":
            return visit["status"] == "review" and final["handoff"]
        case "clarify":
            return final["handoff"] and "exact" in final["message"]
        case "full":
            return visit["slot"] == 9 and bool(final.get("alternatives"))
        case "urgent":
            return final["handoff"] and "Stop using" in final["message"]
        case "unknown":
            return (
                final["handoff"]
                and "₹" not in final["message"]
                and any(log["node"] == "retrieval" for log in final["logs"])
            )
        case "blocked":
            return visit["do_not_call"] and events[0]["action"] == "opt_out"
        case _:
            raise ValueError(f"Missing scenario check for {expected}")


def scenario(case_id: int) -> dict:
    name, inputs, expected = CASES[case_id - 1]
    board = fixture()
    events = [
        run(Turn(visit_id=1, kind=kind, text=text), board) for kind, text in inputs
    ]
    return {
        "id": case_id,
        "name": name,
        "expected": expected,
        "actual": events[-1]["action"],
        "passed": check_outcome(expected, board["visits"][0], events),
        "events": events,
    }
