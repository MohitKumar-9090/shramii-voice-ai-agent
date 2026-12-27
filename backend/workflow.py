"""One graph invocation per customer event. No database objects in trace state."""

from datetime import date, datetime, timezone
from typing import TypedDict
from dataclasses import dataclass
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime
from langgraph.checkpoint.memory import InMemorySaver
from . import detail, rag, store
from .detail import Turn, Facts
from .dispatch import MENU, decide


class State(TypedDict, total=False):
    turn: dict
    facts: dict
    result: dict
    logs: list[dict]
    route: str


@dataclass
class Context:
    board: dict
    db: object = None
    use_model: bool = False
    original_count: int = 0

    def get(self, vid):
        return next((v for v in self.board["visits"] if v["id"] == vid), None)


class UnknownVisit(Exception):
    pass


class DuplicateEvent(Exception):
    pass


def response(action, reason, message, handoff=False, **extra):
    return dict(action=action, reason=reason, message=message, handoff=handoff, **extra)


def step(s, node, route, reason, **data):
    entry = dict(
        node=node, next=route, reason=reason, at=datetime.now(timezone.utc).isoformat()
    )
    return {"logs": s.get("logs", []) + [entry], "route": route, **data}


def finish(s, node, result):
    return step(
        s,
        node,
        "human" if result["handoff"] else "persist",
        result["reason"],
        result=result,
    )


def validate(s: State, runtime: Runtime[Context]):
    t = Turn.model_validate(s["turn"])
    v = runtime.context.get(t.visit_id)
    if not v:
        raise UnknownVisit()
    if v["do_not_call"] and t.kind != "text":
        return finish(
            s,
            "validate",
            response(
                "blocked",
                "Do-not-call preference enforced.",
                "Automated calls are disabled.",
            ),
        )
    if t.kind == "text" and detail.risk(t.text) in ("opt_out", "urgent"):
        return step(
            s, "validate", "calling", "Process inbound safety or consent notice."
        )
    if v["do_not_call"] or v["status"] in ("cancelled", "review"):
        return finish(
            s,
            "validate",
            response(
                "blocked",
                "Contact suppressed or case closed for automation.",
                "This visit is not open for automated contact.",
            ),
        )
    return step(s, "validate", "calling", "Eligible for simulated contact.")


def calling(s: State, runtime: Runtime[Context]):
    t = Turn.model_validate(s["turn"])
    v = runtime.context.get(t.visit_id)
    if t.kind == "start":
        return finish(s, "calling", response("menu", "Opened the IVR menu.", MENU))
    if t.kind == "no_answer":
        v["attempts"] = min(3, v["attempts"] + 1)
        if v["attempts"] >= 3:
            return finish(
                s,
                "calling",
                response(
                    "review",
                    "Three unanswered attempts.",
                    "No more retries. Sent to a coordinator.",
                    True,
                ),
            )
        return finish(
            s,
            "calling",
            response(
                "retry",
                f"No answer on attempt {v['attempts']} of 3.",
                "No answer. Retry later.",
            ),
        )
    if t.kind == "key":
        intent = {"1": "confirm", "2": "cancel", "3": "reschedule"}.get(t.text)
        if not intent:
            v["invalid_keys"] = min(3, v["invalid_keys"] + 1)
            if v["invalid_keys"] >= 3:
                return finish(
                    s,
                    "calling",
                    response(
                        "review",
                        "Three invalid keys.",
                        "A coordinator will assist.",
                        True,
                    ),
                )
            return finish(
                s,
                "calling",
                response(
                    "invalid", "Unrecognized keypad response.", "Invalid key. " + MENU
                ),
            )
        v["invalid_keys"] = 0
        return step(
            s,
            "calling",
            "decision" if intent == "cancel" else "detail",
            f"Key {t.text} means {intent}.",
            facts={"intent": intent},
        )
    return step(s, "calling", "detail", "Customer supplied free text.")


def details(s: State, runtime: Runtime[Context]):
    t = Turn.model_validate(s["turn"])
    ctx = runtime.context
    try:
        f = (
            Facts(**s["facts"])
            if t.kind == "key"
            else detail.extract(
                t.text, date.fromisoformat(ctx.board["tomorrow"]), ctx.use_model
            )
        )
    except Exception:
        return finish(
            s,
            "detail",
            response(
                "error",
                "Extraction failed validation or the model is unavailable.",
                "I could not verify those details. A coordinator will help.",
                True,
            ),
        )
    if f.intent == "urgent" and detail.opted_out(t.text):
        ctx.get(t.visit_id)["do_not_call"] = True
    return step(
        s,
        "detail",
        "retrieval" if f.intent == "question" else "decision",
        f"Parsed intent: {f.intent}.",
        facts=f.model_dump(mode="json"),
    )


def retrieve(s: State):
    try:
        answer, sources = rag.answer(s["turn"]["text"])
    except Exception:
        return finish(
            s,
            "retrieval",
            response(
                "error",
                "Knowledge search failed.",
                "Search is unavailable. A coordinator will follow up.",
                True,
            ),
        )
    if not answer:
        return finish(
            s,
            "retrieval",
            response(
                "unknown",
                "No verified answer in the service guide.",
                "I don’t have a verified answer. A coordinator will follow up.",
                True,
                sources=sources,
            ),
        )
    return finish(
        s,
        "retrieval",
        response(
            "answer", "Matched " + sources[0]["id"] + ".", answer, sources=sources
        ),
    )


def decision(s: State, runtime: Runtime[Context]):
    ctx = runtime.context
    return finish(
        s,
        "decision",
        decide(ctx.board, ctx.get(s["turn"]["visit_id"]), Facts(**s["facts"])),
    )


def human(s: State, runtime: Runtime[Context]):
    v = runtime.context.get(s["turn"]["visit_id"])
    if v["status"] != "cancelled":
        v.update(status="review", pending_intent=None)
    return step(
        s, "human", "persist", "Added to human review and paused automated contact."
    )


def persist(s: State, runtime: Runtime[Context]):
    ctx = runtime.context
    t = Turn.model_validate(s["turn"])
    r = step(
        s,
        "persist",
        "complete",
        "Save booking, response and handoff together."
        if ctx.db
        else "Record in isolated scenario.",
    )
    result = {
        **s["result"],
        "turn": s["turn"],
        "logs": step(r, "complete", "end", "Turn complete.")["logs"],
        "created_at": r["logs"][0]["at"],
    }
    if ctx.db:
        store.persist(ctx.db, ctx.board, t, result, ctx.original_count)
    return {**r, "result": result}


def complete(s: State):
    return {"logs": s["result"]["logs"], "route": "end"}


def build(checkpoint=False):
    g = StateGraph(State, context_schema=Context)
    for name, node in {
        "validate": validate,
        "calling": calling,
        "detail": details,
        "retrieval": retrieve,
        "decision": decision,
        "human": human,
        "persist": persist,
        "complete": complete,
    }.items():
        g.add_node(name, node)
    g.add_edge(START, "validate")
    for name, targets in {
        "validate": ["calling", "persist"],
        "calling": ["detail", "decision", "human", "persist"],
        "detail": ["retrieval", "decision", "human"],
        "retrieval": ["human", "persist"],
        "decision": ["persist", "human"],
    }.items():
        g.add_conditional_edges(name, lambda state: state["route"], targets)
    g.add_edge("human", "persist")
    g.add_edge("persist", "complete")
    g.add_edge("complete", END)
    return g.compile(
        checkpointer=InMemorySaver() if checkpoint else None, name="Repair visit"
    )


graph = build()


def run(t: Turn, board, db=None, use_model=False, workflow=graph):
    ctx = Context(board, db, use_model, len(board["visits"]))
    output = workflow.invoke(
        {"turn": t.model_dump(mode="json")},
        context=ctx,
        config={
            "configurable": {"thread_id": str(t.event_id)},
            "run_id": t.event_id,
            "recursion_limit": 12,
        },
    )
    result = {**output["result"], "logs": output["logs"]}
    return result


def execute(t: Turn):
    with store.connection(True) as db:
        prior = db.execute(
            "select result from responses where event_id=%s", (t.event_id,)
        ).fetchone()
        if prior:
            if prior["result"]["turn"] != t.model_dump(mode="json"):
                raise DuplicateEvent()
            return prior["result"]
        result = run(t, store.snapshot(db), db, True)
    return result
