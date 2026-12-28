"""HTTP boundary for the persistent operator dashboard and isolated reviewer sessions."""

import os
import secrets
from datetime import date
from uuid import UUID

import psycopg
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import dispatch, rag, store, workflow
from .scenarios import CASES, scenario
from .schemas import Resolution, Session, Turn

app = FastAPI(
    title="Shramii repair dispatch",
    version="1.2.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("CORS_ORIGIN", "http://127.0.0.1:5173")],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
public = bool(os.getenv("VERCEL")) or os.getenv("PUBLIC_DEMO", "").lower() in {
    "1",
    "true",
    "yes",
}


def authorize(authorization: str = Header(default="")) -> None:
    if public:
        raise HTTPException(
            403, "Persistent changes are disabled. Use an isolated session."
        )
    token = os.getenv("DEMO_TOKEN")
    if token and not secrets.compare_digest(
        authorization.encode(), f"Bearer {token}".encode()
    ):
        raise HTTPException(403, "A valid operator token is required.")


def problem(status: int, text: str) -> JSONResponse:
    return JSONResponse({"detail": text}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid(_, exc):
    return problem(422, "Invalid input. Check the request fields.")


@app.exception_handler(workflow.UnknownVisit)
async def unknown(_, exc):
    return problem(404, "Visit not found.")


@app.exception_handler(workflow.DuplicateEvent)
@app.exception_handler(psycopg.IntegrityError)
async def conflict(_, exc):
    return problem(409, "Booking or request ID conflict. Refresh and try again.")


@app.exception_handler(psycopg.Error)
async def db_failure(_, exc):
    return problem(503, "Booking database unavailable. Retry using the same event ID.")


@app.get("/api/health")
def health():
    return store.health(public)


@app.get("/api/board")
def board():
    return store.load_board(public, include_history=True)


@app.get("/api/customers")
def customers():
    data = store.load_board(public)
    return [
        {key: row[key] for key in ("customer_id", "name", "area", "do_not_call")}
        for row in data["visits"] + data["waiting"]
    ]


@app.get("/api/visits")
def visits():
    return store.load_board(public)["visits"]


@app.get("/api/technicians")
def technicians():
    return store.load_board(public)["technicians"]


@app.get("/api/availability")
def availability():
    return dispatch.free(store.load_board(public))


@app.get("/api/schedule")
def schedule(day: date | None = None):
    data = store.load_board(public)
    selected = day.isoformat() if day else data["tomorrow"]
    return sorted(
        (visit for visit in data["visits"] if visit["day"] == selected),
        key=lambda visit: (visit["tech_id"], visit["slot"]),
    )


@app.get("/api/waitlist")
def waiting():
    return store.load_board(public)["waiting"]


@app.get("/api/escalations")
def queue():
    if public:
        return []
    with store.connection() as db:
        return store.reviews(db)


@app.get("/api/knowledge")
def knowledge(q: str = Query("", max_length=150)):
    if not q.strip():
        return {"sources": [rag.public_source(doc) for doc in rag.DOCS]}
    hits = rag.search(q)
    answer, sources = rag.answer(q, hits)
    return {"answer": answer, "sources": sources or hits, "handoff": answer is None}


@app.get("/api/graph")
def graph():
    return workflow.graph.get_graph().to_json()


@app.post("/api/calls", dependencies=[Depends(authorize)])
def call(turn: Turn, bg: BackgroundTasks):
    result = workflow.execute(turn)
    bg.add_task(store.export)
    return result


@app.post("/api/escalations/{event_id}/resolve", dependencies=[Depends(authorize)])
def resolve(event_id: UUID, resolution: Resolution):
    if not store.resolve(event_id, resolution.note):
        raise HTTPException(409, "Case unavailable or already resolved.")
    return {"resolved": True}


@app.post("/api/session")
def simulate(session: Session):
    if not public:
        raise HTTPException(403, "Use the persistent calls endpoint.")
    data = store.load_board(public, include_history=True)
    try:
        return workflow.replay(session, data)
    except workflow.CaseUnavailable as exc:
        raise HTTPException(409, "Case unavailable or already resolved.") from exc


@app.get("/api/scenarios")
def cases():
    return [
        {"id": index, "name": case[0], "expected": case[2]}
        for index, case in enumerate(CASES, 1)
    ]


@app.post("/api/scenarios")
def run_cases(case: int | None = Query(None, ge=1, le=len(CASES))):
    return [scenario(i) for i in ([case] if case else range(1, len(CASES) + 1))]
