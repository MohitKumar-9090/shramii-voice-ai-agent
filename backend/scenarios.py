"""Reproducible graph scenarios with no live side effects."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from .workflow import Turn, run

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


def fixture():
    day = (
        datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)
    ).isoformat()
    avail = [
        dict(tech_id=t, day=day, slot=h) for h in [9, 11, 14, 16] for t in [1, 2, 3]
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
    return dict(tomorrow=day, availability=avail, visits=visits, waiting=[])


def scenario(i):
    name, inputs, expected = CASES[i - 1]
    b = fixture()
    events = [run(Turn(visit_id=1, kind=k, text=t), b) for k, t in inputs]
    r = events[-1]
    v = b["visits"][0]
    checks = [
        "Press 1" in r["message"] and v["invalid_keys"] == 1,
        v["attempts"] == 1,
        v["status"] == "review" and r["handoff"],
        r["handoff"] and "exact" in r["message"],
        v["slot"] == 9 and bool(r.get("alternatives")),
        r["handoff"] and "Stop using" in r["message"],
        r["handoff"]
        and "₹" not in r["message"]
        and any(l["node"] == "retrieval" for l in r["logs"]),
        v["do_not_call"] and events[0]["action"] == "opt_out",
    ]
    return dict(
        id=i,
        name=name,
        expected=expected,
        actual=r["action"],
        passed=r["action"] == expected and checks[i - 1],
        events=events,
    )
