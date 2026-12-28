"""PostgreSQL owns booking truth. MongoDB receives idempotent documents after commit."""

import logging
import os
from contextlib import contextmanager
from datetime import date
from functools import lru_cache
from uuid import UUID

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from .schemas import Board, Turn, Visit

load_dotenv()
logger = logging.getLogger(__name__)


@contextmanager
def connection(write: bool = False):
    if not os.getenv("DATABASE_URL"):
        raise psycopg.OperationalError("Missing database configuration")
    with psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row,
        connect_timeout=6,
        prepare_threshold=None,
    ) as db:
        db.execute("set local search_path=dispatch,pg_catalog")
        db.execute("set local lock_timeout='8s'")
        if write:
            db.execute("select pg_advisory_xact_lock(8821301)")
        else:
            db.execute("set transaction isolation level repeatable read, read only")
        yield db


def snapshot(db: psycopg.Connection) -> Board:
    def rows(query: str):
        return db.execute(query).fetchall()

    return Board(
        tomorrow=rows(
            "select ((now() at time zone 'Asia/Kolkata')::date+1)::text as day"
        )[0]["day"],
        visits=rows("""
            select v.id, v.customer_id, c.name, c.area, v.status, v.details, v.attempts,
                   v.invalid_keys, v.pending_intent, p.do_not_call, s.tech_id, s.day::text, s.slot
              from visits v
              join customers c on c.id=v.customer_id
              join preferences p using(customer_id)
              left join schedule s on v.id=s.visit_id
             order by v.id"""),
        waiting=rows("""
            select w.customer_id, c.name, c.area, p.do_not_call, w.day::text, w.slot, w.position
              from waitlist w
              join customers c on c.id=w.customer_id
              join preferences p using(customer_id)
             where allocated_visit is null
             order by position"""),
        technicians=rows("select id,name from technicians order by id"),
        availability=rows(
            "select tech_id,day::text,slot from availability order by day,slot,tech_id"
        ),
    )


def health(public: bool) -> dict:
    with connection() as db:
        if public:
            db.execute("select id from visits limit 1")
            pending = None
        else:
            pending = db.execute(
                "select count(*) n from responses where not exported"
            ).fetchone()["n"]
    mongo = "unconfigured"
    if uri := os.getenv("MONGODB_URI"):
        try:
            collection(uri).database.command("ping")
            mongo = "connected"
        except PyMongoError:
            mongo = "unavailable"
    return {
        "postgres": "connected",
        "mongo": mongo,
        "queued": pending,
        "mode": "isolated" if public else "persistent",
    }


def reviews(db: psycopg.Connection) -> list[dict]:
    return db.execute("""
        select event_id,visit_id,reason,urgent,resolution,created_at
          from escalations order by urgent desc,created_at desc""").fetchall()


def load_board(public: bool, include_history: bool = False) -> dict:
    with connection() as db:
        data = snapshot(db)
        if public and data["availability"]:
            # Move only the disposable copy of the seeded calendar.
            delta = date.fromisoformat(data["tomorrow"]) - date.fromisoformat(
                data["availability"][0]["day"]
            )
            for row in data["availability"] + data["visits"] + data["waiting"]:
                if row["day"]:
                    row["day"] = (date.fromisoformat(row["day"]) + delta).isoformat()
        if not include_history:
            return data
        events = (
            []
            if public
            else [
                row["result"]
                for row in db.execute(
                    "select result from responses order by created_at"
                )
            ]
        )
        return {
            **data,
            "isolated": public,
            "events": events,
            "reviews": [] if public else reviews(db),
        }


def resolve(event_id: UUID, note: str) -> bool:
    with connection(write=True) as db:
        case = db.execute(
            """
            update escalations set resolution=%s,resolved_at=now()
            where event_id=%s and resolved_at is null returning visit_id""",
            (note, event_id),
        ).fetchone()
        if not case:
            return False
        db.execute(
            """
            update visits set status='pending',attempts=0,invalid_keys=0
             where id=%s and status='review' and not exists (
                 select 1 from escalations e where e.visit_id=visits.id and e.resolved_at is null
             )""",
            (case["visit_id"],),
        )
        return True


def previous_result(db: psycopg.Connection, event_id: UUID) -> dict | None:
    row = db.execute(
        "select result from responses where event_id=%s", (event_id,)
    ).fetchone()
    return row["result"] if row else None


def save_booking(db: psycopg.Connection, visit: Visit, allocated: list[Visit]) -> None:
    db.execute(
        """update visits set status=%s, details=%s, attempts=%s, invalid_keys=%s,
                              pending_intent=%s where id=%s""",
        (
            visit["status"],
            Jsonb(visit["details"]),
            visit["attempts"],
            visit["invalid_keys"],
            visit["pending_intent"],
            visit["id"],
        ),
    )
    if visit["do_not_call"]:
        db.execute(
            "update preferences set do_not_call=true where customer_id=%s",
            (visit["customer_id"],),
        )
    if visit["day"] is None:
        db.execute("delete from schedule where visit_id=%s", (visit["id"],))
    else:
        db.execute(
            "update schedule set day=%s,slot=%s,tech_id=%s where visit_id=%s",
            (visit["day"], visit["slot"], visit["tech_id"], visit["id"]),
        )
    for booking in allocated:
        db.execute(
            "insert into visits(id,customer_id) values (%s,%s)",
            (booking["id"], booking["customer_id"]),
        )
        db.execute(
            "insert into schedule(visit_id,tech_id,day,slot) values (%s,%s,%s,%s)",
            (booking["id"], booking["tech_id"], booking["day"], booking["slot"]),
        )
        db.execute(
            "update waitlist set allocated_visit=%s where customer_id=%s",
            (booking["id"], booking["customer_id"]),
        )


def save_event(db: psycopg.Connection, turn: Turn, result: dict) -> None:
    db.execute(
        "insert into responses(event_id,visit_id,kind,reply,result) values(%s,%s,%s,%s,%s)",
        (turn.event_id, turn.visit_id, turn.kind, turn.text, Jsonb(result)),
    )
    if result["handoff"]:
        db.execute(
            "insert into escalations(event_id,visit_id,reason,urgent) values (%s,%s,%s,%s)",
            (
                turn.event_id,
                turn.visit_id,
                result["reason"],
                result["action"] == "urgent",
            ),
        )


@lru_cache(maxsize=2)
def collection(uri: str):
    col = MongoClient(
        uri, serverSelectionTimeoutMS=1800, connectTimeoutMS=1800, socketTimeoutMS=2500
    ).shramii.workflows
    col.create_index([("visit_id", 1), ("created_at", -1)])
    col.create_index([("handoff", 1), ("created_at", -1)])
    return col


def export(limit: int = 20) -> int:
    if not os.getenv("MONGODB_URI"):
        return 0
    try:
        col = collection(os.environ["MONGODB_URI"])
        with connection() as db:
            rows = db.execute(
                "select * from responses where not exported order by created_at limit %s",
                (limit,),
            ).fetchall()
            docs = []
            for row in rows:
                vid = row["visit_id"]
                transcript = [
                    {
                        "customer": r["reply"] or r["kind"],
                        "agent": r["result"]["message"],
                        "time": r["created_at"],
                    }
                    for r in db.execute(
                        "select * from responses where visit_id=%s and created_at<=%s order by created_at",
                        (vid, row["created_at"]),
                    )
                ]
                docs.append(
                    {
                        **row["result"],
                        "_id": str(row["event_id"]),
                        "visit_id": vid,
                        "created_at": row["created_at"],
                        "transcript": transcript,
                    }
                )
        for doc in docs:
            col.replace_one({"_id": doc["_id"]}, doc, upsert=True)
        if rows:
            with connection(True) as db:
                db.execute(
                    "update responses set exported=true where event_id=any(%s)",
                    ([r["event_id"] for r in rows],),
                )
        return len(rows)
    except (PyMongoError, psycopg.Error) as exc:
        logger.warning("Conversation export pending (%s)", type(exc).__name__)
        return 0
