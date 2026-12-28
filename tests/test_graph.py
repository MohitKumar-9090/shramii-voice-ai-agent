import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import detail, main, rag, workflow
from backend.detail import extract
from backend.scenarios import fixture, scenario
from backend.schemas import Facts, Turn
from backend.workflow import run

client = TestClient(main.app)


@pytest.mark.parametrize("i", range(1, 9))
def test_official(i):
    result = scenario(i)
    assert result["passed"], result
    assert all(x["logs"][-1]["node"] == "complete" for x in result["events"])


@pytest.mark.parametrize(
    "line",
    Path("datasets/training_examples.jsonl").read_text(encoding="utf8").splitlines(),
)
def test_dataset(line):
    row = json.loads(line)
    expected = Facts.model_validate(row["output"])
    assert expected == extract(row["input"], date.fromisoformat(row["tomorrow"]), False)


def test_limited_retries():
    for k, t in [("key", "8"), ("no_answer", "")]:
        b = fixture()
        for _ in range(3):
            r = run(Turn(visit_id=1, kind=k, text=t), b)
        assert r["handoff"]
        assert run(Turn(visit_id=1, kind="start"), b)["action"] == "blocked"


@pytest.mark.parametrize("bad", [False, True])
def test_llm_fault(monkeypatch, bad):
    from langchain_core.runnables import RunnableLambda

    monkeypatch.setenv("MODEL_NAME", "test")

    def fake(x):
        if bad:
            return {"intent": "not-a-valid-intent"}
        raise TimeoutError()

    monkeypatch.setattr(detail, "model", lambda: RunnableLambda(fake))
    r = run(Turn(visit_id=1, text="Fridge broken"), fixture(), use_model=True)
    assert r["action"] == "error" and r["handoff"]


@pytest.mark.parametrize(
    ("url", "key"),
    [("https://example.invalid/v1", ""), ("http://example.invalid/v1", "test-only")],
)
def test_model_configuration_fails_before_sending(monkeypatch, url, key):
    monkeypatch.setenv("MODEL_NAME", "test")
    monkeypatch.setenv("MODEL_BASE_URL", url)
    monkeypatch.setenv("MODEL_API_KEY", key)
    with pytest.raises(ValueError, match="HTTPS"):
        detail.model()


def test_search_error(monkeypatch):
    def unavailable(_):
        raise TimeoutError()

    monkeypatch.setattr(rag, "search", unavailable)
    assert run(Turn(visit_id=1, text="How much is inspection?"), fixture())["handoff"]


@pytest.mark.parametrize(
    "q,match",
    [
        ("inspection fee", "299"),
        ("AC filter cleaning price", "450"),
        ("washing machine installation cost", "550"),
        ("hours", "09:00"),
        ("warranty?", None),
        ("AC repair cost", None),
        ("How much will repair cost?", None),
    ],
)
def test_prices(q, match):
    a, s = rag.answer(q)
    if match:
        assert match in a and s[0]["score"] > 0
    else:
        assert a is None


def test_checkpoint():
    g = workflow.build(True)
    t = Turn(visit_id=1, kind="key", text="7")
    run(t, fixture(), workflow=g)
    assert (
        g.get_state({"configurable": {"thread_id": str(t.event_id)}}).values["route"]
        == "end"
    )


def test_api_validation_and_failures(monkeypatch):
    monkeypatch.setattr(main, "public", False)
    monkeypatch.delenv("DEMO_TOKEN", raising=False)
    for body in [
        {"visit_id": 1, "text": "  "},
        {"visit_id": 1, "kind": "key", "text": "73"},
        {"visit_id": -1},
    ]:
        assert client.post("/api/calls", json=body).status_code == 422
    monkeypatch.setenv("DATABASE_URL", "postgresql://127.0.0.1:1/postgres")
    assert client.get("/api/health").status_code == 503
    monkeypatch.setattr(main, "public", True)
    assert (
        client.post("/api/calls", json={"visit_id": 1, "text": "cancel"}).status_code
        == 403
    )


def test_combined_safety_and_consent():
    b = fixture()
    r = run(Turn(visit_id=1, text="Sparks! Do not call me again."), b)
    assert r["action"] == "urgent" and b["visits"][0]["do_not_call"]


def test_success_and_change():
    b = fixture()
    r = run(
        Turn(visit_id=1, text="Confirm, fridge not cooling, near Mall, tomorrow 9 am"),
        b,
    )
    assert r["action"] == "confirmed"
    assert (
        run(Turn(visit_id=1, text="Actually, I will not be home."), b)["action"]
        == "contradiction"
    )
    assert b["visits"][0]["status"] == "review"


def test_api_scenarios():
    assert len(client.post("/api/scenarios").json()) == 8
    assert client.post("/api/scenarios?case=5").json()[0]["passed"]
    assert client.post("/api/scenarios?case=0").status_code == 422


@pytest.mark.parametrize("text", ["Do not cancel", "Confirm or cancel", "कैंसल मत करना"])
def test_conflicting_instructions(text):
    board = fixture()
    assert run(Turn(visit_id=1, text=text), board)["handoff"]
    assert board["visits"][0]["tech_id"] == 1


def test_repair_question_cannot_borrow_a_price():
    assert rag.answer("After inspection how much is the repair?")[0] is None
    assert rag.answer("AC filter cleaning warranty?")[0] is None


def test_day_after_tomorrow():
    f = extract("Reschedule day after tomorrow at 4 pm", date(2026, 12, 28), False)
    assert (f.preferred_date, f.preferred_slot, f.intent) == (
        date(2026, 12, 29),
        16,
        "reschedule",
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Please don’t confirm", "contradiction"),
        ("I don't want to confirm, AC broken, near Park, tomorrow at 9 am", "clarify"),
        ("Don't reschedule, AC broken, near Park, tomorrow at 4 pm", "clarify"),
        ("No, do not come tomorrow", "contradiction"),
        ("I need to know if I can cancel", "answer"),
        ("yes, no, cancel", "clarify"),
        ("Sparks, 2026-02-30", "urgent"),
        ("There is smoke. Don't call me again", "urgent"),
        ("कल मुझे फोन मत करना", "opt_out"),
    ],
)
def test_intent_priority(text, expected):
    board = fixture()
    result = run(Turn(visit_id=1, text=text), board)
    assert result["action"] == expected
    assert board["visits"][0]["slot"] == 9
    if expected == "urgent":
        assert result["handoff"] and result["details"]["urgency"] == "urgent"


def test_model_only_receives_incomplete_language(monkeypatch):
    from langchain_core.runnables import RunnableLambda

    calls = []

    def predict(prompt):
        calls.append(prompt.messages[-1].content)
        return {
            "appliance": "AC",
            "problem": "rattles",
            "landmark": "Fabricated place",
        }

    monkeypatch.setenv("MODEL_NAME", "test")
    monkeypatch.setattr(detail, "model", lambda: RunnableLambda(predict))
    for text in [
        "Tomorrow 9 am",
        "Confirm",
        "Please reschedule.",
        "AC not cooling, near Park, tomorrow 9 am",
        "Cancel",
        "How much?",
        "Smoke",
        "Do not call",
    ]:
        extract(text, date.today())
    facts = extract("My AC rattles", date.today())
    assert calls == ["My AC rattles"]
    assert facts.problem == "rattles" and facts.landmark is None


def test_details_alone_cannot_change_a_booking():
    board = fixture()
    result = run(Turn(visit_id=1, text="AC broken, near Mall, tomorrow 4 pm"), board)
    assert result["action"] == "collect" and board["visits"][0]["slot"] == 9


def test_strict_turn_and_session_validation(monkeypatch):
    monkeypatch.setattr(main, "public", True)
    for body in [
        {"visit_id": True, "kind": "start"},
        {"visit_id": 1, "text": "hello\x00world"},
        {"resolve": "312b3d1c-55a6-402a-8b28-004b935d1818", "note": "    "},
    ]:
        assert client.post("/api/session", json={"actions": [body]}).status_code == 422
    assert (
        client.post(
            "/api/session", json={"actions": [{"visit_id": 1, "kind": "start"}] * 33}
        ).status_code
        == 422
    )


def test_dashboard_token(monkeypatch):
    monkeypatch.setattr(main, "public", False)
    monkeypatch.setenv("DEMO_TOKEN", "test-only")
    monkeypatch.setattr(workflow, "execute", lambda turn: {"action": "menu"})
    monkeypatch.setattr(main.store, "export", lambda: 0)
    body = {"visit_id": 1, "kind": "start"}
    assert client.post("/api/calls", json=body).status_code == 403
    assert (
        client.post(
            "/api/calls", json=body, headers={"Authorization": "Bearer test-only"}
        ).status_code
        == 200
    )
