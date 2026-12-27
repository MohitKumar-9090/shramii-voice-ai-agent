"""PostgreSQL owns booking truth. MongoDB receives idempotent documents after commit."""

import os
from contextlib import contextmanager
from functools import lru_cache
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from dotenv import load_dotenv

load_dotenv()


@contextmanager
def connection(write=False):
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


def snapshot(db):
    q = lambda sql: db.execute(sql).fetchall()
    return dict(
        tomorrow=q("select ((now() at time zone 'Asia/Kolkata')::date+1)::text as day")[
            0
        ]["day"],
        visits=q("""select v.id,v.customer_id,c.name,c.area,v.status,v.details,v.attempts,v.invalid_keys,v.pending_intent,p.do_not_call,s.tech_id,s.day::text,s.slot
          from visits v join customers c on c.id=v.customer_id join preferences p using(customer_id) left join schedule s on v.id=s.visit_id order by v.id"""),
        waiting=q("""select w.customer_id,c.name,c.area,p.do_not_call,w.day::text,w.slot,w.position from waitlist w
        join customers c on c.id=w.customer_id join preferences p using(customer_id) where allocated_visit is null order by position"""),
        technicians=q("select id,name from technicians order by id"),
        availability=q(
            "select tech_id,day::text,slot from availability order by day,slot,tech_id"
        ),
    )


def history(db, vid):
    return [
        r["result"]
        for r in db.execute(
            "select result from responses where visit_id=%s order by created_at", (vid,)
        )
    ]


def persist(db, b, turn, result, original_count):
    v = next(v for v in b["visits"] if v["id"] == turn.visit_id)
    db.execute(
        """update visits set status=%s,details=%s,attempts=%s,invalid_keys=%s,pending_intent=%s where id=%s""",
        (
            v["status"],
            Jsonb(v["details"]),
            v["attempts"],
            v["invalid_keys"],
            v["pending_intent"],
            v["id"],
        ),
    )
    if v["do_not_call"]:
        db.execute(
            "update preferences set do_not_call=true where customer_id=%s",
            (v["customer_id"],),
        )
    if v["day"] is None:
        db.execute("delete from schedule where visit_id=%s", (v["id"],))
    else:
        db.execute(
            "update schedule set day=%s,slot=%s,tech_id=%s where visit_id=%s",
            (v["day"], v["slot"], v["tech_id"], v["id"]),
        )
    for a in b["visits"][original_count:]:
        db.execute(
            "insert into visits(id,customer_id) values (%s,%s)",
            (a["id"], a["customer_id"]),
        )
        db.execute(
            "insert into schedule(visit_id,tech_id,day,slot) values (%s,%s,%s,%s)",
            (a["id"], a["tech_id"], a["day"], a["slot"]),
        )
        db.execute(
            "update waitlist set allocated_visit=%s where customer_id=%s",
            (a["id"], a["customer_id"]),
        )
    db.execute(
        "insert into responses(event_id,visit_id,kind,reply,result) values(%s,%s,%s,%s,%s)",
        (turn.event_id, v["id"], turn.kind, turn.text, Jsonb(result)),
    )
    if result["handoff"]:
        db.execute(
            "insert into escalations(event_id,visit_id,reason,urgent) values (%s,%s,%s,%s)",
            (turn.event_id, v["id"], result["reason"], result["action"] == "urgent"),
        )


@lru_cache(maxsize=2)
def collection(uri):
    col = MongoClient(
        uri, serverSelectionTimeoutMS=1800, connectTimeoutMS=1800, socketTimeoutMS=2500
    ).shramii.workflows
    col.create_index([("visit_id", 1), ("created_at", -1)])
    col.create_index([("handoff", 1), ("created_at", -1)])
    return col


def export(limit=20):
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
    except (PyMongoError, psycopg.Error):
        return 0
