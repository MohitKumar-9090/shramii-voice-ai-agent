"""Two mock traces. Sharing is opt-in. Never include database clients in trace inputs."""

import argparse
import json
import os
import time
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from langchain_core.tracers.context import collect_runs
from langsmith import Client, traceable, tracing_context

from backend.scenarios import fixture
from backend.schemas import Turn
from backend.workflow import UnknownVisit, build, run


@traceable(name="Confirmed visit with policy lookup")
def success():
    board = fixture()
    g = build(True)
    turns = [
        Turn(visit_id=1, text="How much is the inspection fee?"),
        Turn(visit_id=1, kind="key", text="1"),
        Turn(visit_id=1, text="AC not cooling, near Park, tomorrow 9 am"),
    ]
    results = [run(t, board, use_model=True, workflow=g) for t in turns]
    if results[-1]["action"] != "confirmed":
        raise RuntimeError("Visit did not reach confirmed state")
    return results


@traceable(name="Rejected visit reference")
def failure():
    return run(Turn(visit_id=999, kind="start"), fixture(), workflow=build(True))


def main():
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--share",
        action="store_true",
        help="Publish two mock traces and verify anonymously",
    )
    args = parser.parse_args()
    if args.share and not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY in the private environment.")
    ids = [uuid4(), uuid4()]
    project = os.getenv("LANGSMITH_PROJECT") or "shramii-visits"
    client = Client() if args.share else None
    with (
        tracing_context(enabled=args.share, project_name=project, client=client),
        collect_runs() as recorder,
    ):
        results = success(langsmith_extra={"run_id": ids[0]})
        try:
            failure(langsmith_extra={"run_id": ids[1]})
        except UnknownVisit as exc:
            failure_log = {"type": type(exc).__name__, "message": str(exc)}
        else:
            raise RuntimeError("Unknown visit should fail")
    print(results[-1]["action"], failure_log)
    if not args.share:
        Path("docs/local-traces.json").write_text(
            json.dumps(
                {
                    "success": results,
                    "failure": failure_log,
                    "runs": [
                        {"id": str(run.id), "name": run.name, "failed": bool(run.error)}
                        for run in recorder.traced_runs
                    ],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf8",
        )
        return
    client.flush()
    for i, uid in enumerate(ids):
        for attempt in range(12):
            try:
                record = client.read_run(uid)
                if record.end_time:
                    break
            except Exception:
                if attempt == 11:
                    raise
            time.sleep(2)
        if not record.end_time or bool(record.error) != bool(i):
            raise RuntimeError("Unexpected trace state")
        url = client.share_run(uid)
        # Verify with an independent client that has no authorization header.
        import httpx

        token = url.split("/public/")[1].split("/")[0]
        # Public cloud pages sit behind a firewall that rejects non-browser clients.
        browser = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        with httpx.Client(follow_redirects=True, timeout=20, headers=browser) as anon:
            page = anon.get(url)
            page.raise_for_status()
            public = anon.get(str(client.api_url).rstrip("/") + f"/public/{token}/run")
            public.raise_for_status()
            if str(uid) not in public.text:
                raise RuntimeError("Trace visibility not verified")
        print("Failed" if i else "Successful", url)


if __name__ == "__main__":
    main()
