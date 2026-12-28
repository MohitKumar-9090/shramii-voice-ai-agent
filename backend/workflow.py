"""One LangGraph run per customer turn. Database handles stay out of traced state."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import TypedDict

from langchain_core.exceptions import OutputParserException
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from openai import OpenAIError
from psycopg import Connection

from . import detail, rag, store
from .calling import handle_call
from .dispatch import decide
from .schemas import Board, Facts, Session, Turn, Visit


class State(TypedDict, total=False):
    turn: Turn
    facts: Facts
    result: dict
    logs: list[dict]
    route: str


@dataclass
class Context:
    board: Board
    visit: Visit | None
    db: Connection | None
    use_model: bool
    original_count: int


class UnknownVisit(ValueError):
    """The requested visit is absent from this board."""


class DuplicateEvent(ValueError):
    """A UUID already belongs to a different request."""


def step(state: State, node: str, route: str, reason: str, **updates) -> dict:
    entry = {
        "node": node,
        "next": route,
        "reason": reason,
        "at": datetime.now(UTC).isoformat(),
    }
    return {"logs": [*state.get("logs", []), entry], "route": route, **updates}


def finish(state: State, node: str, result: dict) -> dict:
    route = "human" if result["handoff"] else "persist"
    return step(state, node, route, result["reason"], result=result)


def validate(state: State, runtime: Runtime[Context]):
    turn = state["turn"]
    visit = runtime.context.visit
    if visit is None:
        raise UnknownVisit(f"Visit {turn.visit_id} is not on the board")
    if turn.kind == "text" and detail.risk(turn.text) in {"opt_out", "urgent"}:
        return step(
            state, "validate", "calling", "Process inbound safety or consent notice."
        )
    if visit["do_not_call"] or visit["status"] in {"cancelled", "review"}:
        reason = (
            "Do-not-call preference enforced."
            if visit["do_not_call"]
            else "Visit closed or awaiting review."
        )
        return finish(
            state,
            "validate",
            {
                "action": "blocked",
                "reason": reason,
                "message": "Automated calls are disabled for this visit.",
                "handoff": False,
            },
        )
    return step(state, "validate", "calling", "Eligible for simulated contact.")


def calling(state: State, runtime: Runtime[Context]):
    turn = state["turn"]
    result = handle_call(runtime.context.visit, turn)
    if isinstance(result, Facts):
        route = "decision" if result.intent == "cancel" else "detail"
        return step(
            state,
            "calling",
            route,
            f"Key {turn.text} means {result.intent}.",
            facts=result,
        )
    if result is not None:
        return finish(state, "calling", result)
    return step(state, "calling", "detail", "Customer supplied free text.")


def details(state: State, runtime: Runtime[Context]):
    turn = state["turn"]
    ctx = runtime.context
    try:
        facts = state.get("facts") or detail.extract(
            turn.text, date.fromisoformat(ctx.board["tomorrow"]), ctx.use_model
        )
    except (OpenAIError, OutputParserException, TimeoutError, ValueError):
        return finish(
            state,
            "detail",
            {
                "action": "error",
                "reason": "The customer’s visit details could not be verified.",
                "message": "I couldn’t verify those details. A coordinator will follow up with you.",
                "handoff": True,
            },
        )
    if facts.intent == "urgent" and detail.opted_out(turn.text):
        ctx.visit["do_not_call"] = True
    route = "retrieval" if facts.intent == "question" else "decision"
    return step(state, "detail", route, f"Parsed intent: {facts.intent}.", facts=facts)


def retrieve(state: State):
    try:
        answer, sources = rag.answer(state["turn"].text)
    except (OSError, ValueError, RuntimeError):
        return finish(
            state,
            "retrieval",
            {
                "action": "error",
                "reason": "The service guide was unavailable.",
                "message": "I can’t check that right now. A coordinator will follow up with you.",
                "handoff": True,
            },
        )
    if not answer:
        return finish(
            state,
            "retrieval",
            {
                "action": "unknown",
                "reason": "The service guide does not cover the customer’s question.",
                "message": (
                    sources[0]["answer"] + " A coordinator will follow up with you."
                    if sources
                    else "I don’t have a reliable answer to that question. A coordinator will follow up with you."
                ),
                "handoff": True,
                "sources": sources,
            },
        )
    return finish(
        state,
        "retrieval",
        {
            "action": "answer",
            "reason": "Matched " + sources[0]["id"] + ".",
            "message": answer,
            "handoff": False,
            "sources": sources,
        },
    )


def decision(state: State, runtime: Runtime[Context]):
    ctx = runtime.context
    return finish(state, "decision", decide(ctx.board, ctx.visit, state["facts"]))


def human(state: State, runtime: Runtime[Context]):
    visit = runtime.context.visit
    if visit["status"] != "cancelled":
        visit.update(status="review", pending_intent=None)
    result = state["result"]
    if "details" in result:
        result = {
            **result,
            "details": {**result["details"], "confirmation_status": visit["status"]},
        }
    return step(
        state,
        "human",
        "persist",
        "Pause automated calls and request human review.",
        result=result,
    )


def persist(state: State, runtime: Runtime[Context]):
    ctx = runtime.context
    if ctx.db:
        store.save_booking(ctx.db, ctx.visit, ctx.board["visits"][ctx.original_count :])
    reason = (
        "Booking changes staged in PostgreSQL."
        if ctx.db
        else "Recorded on the isolated board."
    )
    return step(state, "persist", "complete", reason)


def complete(state: State, runtime: Runtime[Context]):
    final = step(state, "complete", "end", "Turn complete.")
    turn = state["turn"]
    result = {
        **state["result"],
        "turn": turn.model_dump(mode="json"),
        "logs": final["logs"],
        "created_at": final["logs"][0]["at"],
    }
    if runtime.context.db:
        store.save_event(runtime.context.db, turn, result)
    return {**final, "result": result}


def build(checkpoint: bool = False):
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


def run(
    turn: Turn,
    board: Board,
    db: Connection | None = None,
    use_model: bool = False,
    workflow=graph,
) -> dict:
    visit = next((v for v in board["visits"] if v["id"] == turn.visit_id), None)
    context = Context(board, visit, db, use_model, len(board["visits"]))
    output = workflow.invoke(
        {"turn": turn},
        context=context,
        config={
            "configurable": {"thread_id": str(turn.event_id)},
            "run_id": turn.event_id,
            "recursion_limit": 12,
        },
    )
    return output["result"]


def execute(turn: Turn) -> dict:
    with store.connection(write=True) as db:
        prior = store.previous_result(db, turn.event_id)
        if prior:
            if prior["turn"] != turn.model_dump(mode="json"):
                raise DuplicateEvent("Mismatched payload for existing event")
            return prior
        return run(turn, store.snapshot(db), db, use_model=True)


class CaseUnavailable(ValueError):
    """The review was already closed or is not part of this session."""


def replay(session: Session, board: dict) -> dict:
    """Rebuild one reviewer session without granting database writes."""
    seen = set()
    for action in session.actions:
        if isinstance(action, Turn):
            if action.event_id in seen:
                raise DuplicateEvent("Duplicate demo event")
            seen.add(action.event_id)
            result = run(action, board)
            board["events"].append(result)
            if result["handoff"]:
                board["reviews"].append(
                    {
                        "event_id": str(action.event_id),
                        "visit_id": action.visit_id,
                        "reason": result["reason"],
                        "urgent": result["action"] == "urgent",
                        "resolution": None,
                    }
                )
            continue
        case = next(
            (
                item
                for item in board["reviews"]
                if item["event_id"] == str(action.resolve)
            ),
            None,
        )
        if not case or case["resolution"]:
            raise CaseUnavailable()
        case["resolution"] = action.note
        visit = next(item for item in board["visits"] if item["id"] == case["visit_id"])
        still_open = any(
            item["visit_id"] == visit["id"] and not item["resolution"]
            for item in board["reviews"]
        )
        if visit["status"] == "review" and not still_open:
            visit.update(status="pending", invalid_keys=0, attempts=0)
    return board
