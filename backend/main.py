from datetime import date
from uuid import UUID
import os, secrets
from fastapi import FastAPI, Depends, Header, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError
import psycopg
from . import workflow, store, rag
from .detail import Turn
from .scenarios import CASES, scenario

app = FastAPI(
    title="Shramii • Repair dispatch",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("CORS_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
public = bool(os.getenv("VERCEL") or os.getenv("PUBLIC_DEMO"))


def authorize(authorization: str = Header(default="")):
    token = os.getenv("DEMO_TOKEN")
    if (
        public
        or token
        and (
            not token
            or not secrets.compare_digest(
                authorization.encode(), ("Bearer " + token).encode()
            )
        )
    ):
        raise HTTPException(403, "Writes are restricted. Use an isolated demo session.")


def problem(status, text):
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
    with store.connection() as db:
        backlog = (
            None
            if public
            else db.execute(
                "select count(*) n from responses where not exported"
            ).fetchone()["n"]
        )
    mongo = "unconfigured"
    if os.getenv("MONGODB_URI"):
        try:
            store.collection(os.environ["MONGODB_URI"]).database.command("ping")
            mongo = "connected"
        except PyMongoError:
            mongo = "unavailable"
    return {
        "postgres": "connected",
        "mongo": mongo,
        "queued": backlog,
        "mode": "isolated" if public else "persistent",
    }


def reviews(db):
    return db.execute("""select event_id,visit_id,reason,urgent,resolution,created_at from escalations
     order by urgent desc,created_at desc""").fetchall()


@app.get("/api/board")
def board():
    with store.connection() as db:
        b = store.snapshot(db)
        if public:
            # Shift the fictional fixture to tomorrow without modifying the database.
            delta = date.fromisoformat(b["tomorrow"]) - date.fromisoformat(
                b["availability"][0]["day"]
            )
            for x in b["availability"] + b["visits"] + b["waiting"]:
                if x["day"]:
                    x["day"] = (date.fromisoformat(x["day"]) + delta).isoformat()
        b["isolated"] = public
        b["reviews"] = [] if public else reviews(db)
        b["events"] = (
            []
            if public
            else [
                r["result"]
                for r in db.execute("select result from responses order by created_at")
            ]
        )
        return b


@app.get("/api/customers")
def customers():
    b = board()
    return [
        {k: v[k] for k in ["customer_id", "name", "area", "do_not_call"]}
        for v in b["visits"] + b["waiting"]
    ]


@app.get("/api/visits")
def visits():
    return board()["visits"]


@app.get("/api/technicians")
def techs():
    return board()["technicians"]


@app.get("/api/availability")
def availability():
    b = board()
    from .dispatch import free

    return [
        a for day in sorted({x["day"] for x in b["availability"]}) for a in free(b, day)
    ]


@app.get("/api/schedule")
def schedule(day: date | None = None):
    b = board()
    return sorted(
        [v for v in b["visits"] if v["day"] == (str(day) if day else b["tomorrow"])],
        key=lambda v: (v["tech_id"], v["slot"]),
    )


@app.get("/api/waitlist")
def waiting():
    return board()["waiting"]


@app.get("/api/escalations")
def queue():
    return board()["reviews"]


@app.get("/api/knowledge")
def knowledge(q: str = Query("", max_length=150)):
    if not q.strip():
        return {"sources": rag.DOCS}
    answer, sources = rag.answer(q)
    return {
        "answer": answer,
        "sources": sources or rag.search(q),
        "handoff": not answer,
    }


@app.get("/api/graph")
def graph():
    return workflow.graph.get_graph().to_json()


@app.post("/api/calls", dependencies=[Depends(authorize)])
def call(t: Turn, bg: BackgroundTasks):
    result = workflow.execute(t)
    bg.add_task(store.export)
    return result


class Resolution(BaseModel):
    note: str = Field(min_length=1, max_length=240, pattern=r".*\S.*")


@app.post("/api/escalations/{event_id}/resolve", dependencies=[Depends(authorize)])
def resolve(event_id: UUID, r: Resolution):
    with store.connection(True) as db:
        row = db.execute(
            "update escalations set resolution=%s,resolved_at=now() where event_id=%s and resolved_at is null returning visit_id",
            (r.note, event_id),
        ).fetchone()
        if not row:
            raise HTTPException(409, "Case unavailable or already resolved.")
        db.execute(
            """update visits set status='pending',attempts=0,invalid_keys=0 where id=%s and status='review'
        and not exists (select 1 from escalations e where e.visit_id=visits.id and e.resolved_at is null)""",
            (row["visit_id"],),
        )
    return {"resolved": True}


class DemoResolution(Resolution):
    resolve: UUID


class Session(BaseModel):
    actions: list[Turn | DemoResolution] = Field(max_length=32)


@app.post("/api/session")
def simulate(session: Session):
    if not public:
        raise HTTPException(403, "Use the persistent calls endpoint.")
    b = board()
    seen = set()
    for action in session.actions:
        if isinstance(action, Turn):
            if action.event_id in seen:
                raise workflow.DuplicateEvent()
            seen.add(action.event_id)
            result = workflow.run(action, b)
            b["events"].append(result)
            if result["handoff"]:
                b["reviews"].append(
                    {
                        "event_id": str(action.event_id),
                        "visit_id": action.visit_id,
                        "reason": result["reason"],
                        "urgent": result["action"] == "urgent",
                        "resolution": None,
                    }
                )
        else:
            case = next(
                (
                    x
                    for x in b["reviews"]
                    if x["event_id"] == str(action.resolve) and not x["resolution"]
                ),
                None,
            )
            if not case:
                raise HTTPException(409, "Case unavailable.")
            case["resolution"] = action.note
            v = next(v for v in b["visits"] if v["id"] == case["visit_id"])
            if v["status"] == "review" and not any(
                x["visit_id"] == v["id"] and not x["resolution"] for x in b["reviews"]
            ):
                v.update(status="pending", invalid_keys=0, attempts=0)
    return b


@app.get("/api/scenarios")
def cases():
    return [{"id": i, "name": c[0], "expected": c[2]} for i, c in enumerate(CASES, 1)]


@app.post("/api/scenarios")
def tests(case: int | None = Query(None, ge=1, le=8)):
    return [scenario(i) for i in ([case] if case else range(1, 9))]
