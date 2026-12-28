"""Requires the explicitly configured disposable TEST_DATABASE_URL and test MongoDB."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend import main, store
from backend.schemas import Turn
from backend.workflow import execute

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="disposable PostgreSQL not configured"
)
client = TestClient(main.app)


@pytest.fixture(scope="module", autouse=True)
def database():
    url = os.environ["TEST_DATABASE_URL"]
    assert url != os.getenv("DATABASE_URL")
    with psycopg.connect(url) as db:
        assert (
            db.execute("select to_regclass('dispatch.visits')").fetchone()[0] is None
        ), "Use an empty test database"
        for p in sorted(Path("supabase/migrations").glob("*.sql")):
            db.execute(p.read_text(encoding="utf8"))
        db.execute(Path("database/seed.sql").read_text(encoding="utf8"))
    with pytest.MonkeyPatch.context() as m:
        m.setenv(
            "DATABASE_URL",
            psycopg.conninfo.make_conninfo(url, options="-c role=dispatch_app"),
        )
        m.delenv("MODEL_NAME", raising=False)
        m.delenv("DEMO_TOKEN", raising=False)
        m.setattr(main, "public", False)
        yield


def test_endpoints(monkeypatch):
    for path in [
        "health",
        "board",
        "visits",
        "customers",
        "schedule",
        "technicians",
        "availability",
        "waitlist",
        "escalations",
        "knowledge?q=inspection",
        "graph",
        "scenarios",
        "openapi.json",
    ]:
        assert client.get("/api/" + path).status_code == 200, path
    assert len(client.get("/api/schedule").json()) == 10
    assert len(client.get("/api/customers").json()) == 14
    assert (
        client.post("/api/calls", json={"visit_id": 500, "kind": "start"}).status_code
        == 404
    )
    monkeypatch.setattr(main, "public", True)
    resp = client.post(
        "/api/session", json={"actions": [{"visit_id": 1, "kind": "key", "text": "2"}]}
    )
    assert resp.json()["visits"][0]["status"] == "cancelled"
    assert client.get("/api/board").json()["visits"][0]["status"] == "pending"


def test_real_documents_and_resolution():
    t = Turn(visit_id=1, text="How much will the repair cost?")
    body = t.model_dump(mode="json")
    resp = client.post("/api/calls", json=body)
    assert resp.status_code == 200 and resp.json()["handoff"]
    assert client.post("/api/calls", json=body).json() == resp.json()
    assert client.post("/api/calls", json={**body, "text": "cancel"}).status_code == 409
    doc = store.collection(os.environ["MONGODB_URI"]).find_one(
        {"_id": str(t.event_id), "handoff": True}
    )
    assert (
        doc
        and doc["transcript"][0]["customer"] == t.text
        and doc["logs"][-1]["node"] == "complete"
    )
    path = f"/api/escalations/{t.event_id}/resolve"
    assert client.post(path, json={"note": "Estimate arranged"}).status_code == 200
    assert client.post(path, json={"note": "again"}).status_code == 409


def test_pg_constraints():
    for query, exception in [
        (
            "update schedule set slot=10 where visit_id=1",
            psycopg.errors.ForeignKeyViolation,
        ),
        (
            "update schedule set tech_id=2 where visit_id=1",
            psycopg.errors.UniqueViolation,
        ),
    ]:
        with pytest.raises(exception), store.connection(True) as db:
            db.execute(query)


def test_concurrent_and_waiting():
    def book(vid):
        return execute(
            Turn(
                visit_id=vid,
                text="Reschedule, fridge not cooling, near school, tomorrow 4 pm",
            )
        )["action"]

    with ThreadPoolExecutor(3) as pool:
        r = list(pool.map(book, [1, 2, 3]))
    assert sorted(r) == ["full", "rescheduled", "rescheduled"]
    with store.connection() as db:
        assert (
            db.execute("select count(*) n from schedule where slot=16").fetchone()["n"]
            == 3
        )
        assert [x["customer_id"] for x in store.snapshot(db)["waiting"]] == [12, 14]
    assert execute(Turn(visit_id=4, kind="key", text="2"))["action"] == "cancelled"
    with store.connection() as db:
        assert db.execute(
            "select allocated_visit from waitlist where customer_id=12"
        ).fetchone()["allocated_visit"]


def test_outbox_and_optout(monkeypatch):
    t = Turn(visit_id=6, text="Do not call me again.")
    with monkeypatch.context() as m:
        m.setenv("MONGODB_URI", "mongodb://127.0.0.1:1/")
        assert execute(t)["action"] == "opt_out"
        assert store.export() == 0
    assert execute(Turn(visit_id=6, kind="start"))["action"] == "blocked"
    assert store.export() > 0
    assert store.collection(os.environ["MONGODB_URI"]).find_one(
        {"_id": str(t.event_id)}
    )


def test_restricted_database_roles():
    with store.connection() as db:
        assert (
            db.execute("select current_user as name").fetchone()["name"]
            == "dispatch_app"
        )
        for table, column in [
            ("visits", "customer_id"),
            ("responses", "result"),
            ("schedule", "visit_id"),
            ("escalations", "reason"),
        ]:
            assert not db.execute(
                "select has_column_privilege(current_user,%s,%s,'UPDATE') as allowed",
                (table, column),
            ).fetchone()["allowed"]
    with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as db:
        db.execute("set local role dispatch_reader")
        assert (
            db.execute("select count(*) from dispatch.availability").fetchone()[0] == 84
        )
        assert not db.execute(
            "select has_table_privilege('dispatch.responses','SELECT')"
        ).fetchone()[0]
        assert not db.execute(
            "select has_table_privilege('dispatch.schedule','INSERT,UPDATE,DELETE')"
        ).fetchone()[0]


def test_multiple_reviews_and_consent():
    visit_id = 7
    first = Turn(visit_id=visit_id, text="Sparks from appliance")
    second = Turn(visit_id=visit_id, text="Smoke! Do not call again")
    for t in (first, second):
        assert execute(t)["handoff"]
    assert store.resolve(first.event_id, "Received")
    assert next(v for v in main.visits() if v["id"] == visit_id)["status"] == "review"
    assert store.resolve(second.event_id, "Follow-up arranged")
    assert execute(Turn(visit_id=visit_id, kind="start"))["action"] == "blocked"


def test_event_write_failure_rolls_back(monkeypatch):
    def fail(*args):
        raise psycopg.OperationalError()

    before = main.schedule(None)
    monkeypatch.setattr(store, "save_event", fail)
    assert (
        client.post(
            "/api/calls", json={"visit_id": 8, "kind": "key", "text": "2"}
        ).status_code
        == 503
    )
    assert main.schedule(None) == before
