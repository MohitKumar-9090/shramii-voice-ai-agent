import re

import pytest

from backend import rag
from backend.scenarios import fixture, scenario
from backend.schemas import Turn
from backend.workflow import run


def assert_english(result):
    for text in [
        result["message"],
        result["reason"],
        *(log["reason"] for log in result["logs"]),
    ]:
        assert not re.search(r"[\u0900-\u097f]", text), text
        assert re.search("[A-Za-z]", text)


@pytest.mark.parametrize(
    "reply",
    [
        "AC not cooling, near Park, tomorrow 9 am",
        "एसी ठंडा नहीं कर रहा, मंदिर के पास, कल सुबह ९ बजे",
        "AC cooling nahi kar raha, Metro ke paas, kal 9 am",
    ],
)
def test_english_confirmation_preserves_customer_input(reply):
    board = fixture()
    run(Turn(visit_id=1, kind="key", text="1"), board)
    result = run(Turn(visit_id=1, text=reply), board)
    assert result["action"] == "confirmed" and "9:00 AM IST" in result["message"]
    assert result["turn"]["text"] == reply
    assert result["details"]["appliance"] == "AC"
    assert_english(result)


@pytest.mark.parametrize(
    ("reply", "expected", "phrase"),
    [
        ("What is the inspection fee?", "answer", "₹299"),
        ("जाँच का शुल्क कितना है?", "answer", "₹299"),
        ("Jaanch ka kitna charge hai?", "answer", "₹299"),
        ("मरम्मत का खर्च कितना है?", "unknown", "coordinator"),
        ("Repair ka kharcha kitna hai?", "unknown", "coordinator"),
        ("मुझे कॉल मत करो", "opt_out", "automated calls"),
        ("कल की बुकिंग रद्द करो", "cancelled", "cancelled"),
        ("jalne ki smell aa rahi hai", "urgent", "Stop using"),
        ("कल सुबह 11 बजे समय बदल दो", "full", "4:00 PM"),
        ("कितनी वारंटी है?", "unknown", "coordinator"),
    ],
)
def test_multilingual_input_english_output(reply, expected, phrase):
    result = run(Turn(visit_id=1, text=reply), fixture())
    assert result["action"] == expected and phrase in result["message"]
    assert result["turn"]["text"] == reply
    assert_english(result)


def test_only_public_policy_text_reaches_customer():
    for doc in rag.DOCS:
        source = rag.public_source(doc)
        assert set(source) == {"id", "title", "answer"}
        assert not re.search(r"[\u0900-\u097f]", source["title"] + source["answer"])
    assert all("terms" not in hit for hit in rag.search("जाँच"))


def test_transcript_preserves_original_spacing_and_script():
    original = "  जाँच का  शुल्क कितना है?  "
    result = run(Turn(visit_id=1, text=original), fixture())
    assert result["turn"]["text"] == original
    assert result["action"] == "answer"
    assert_english(result)


def test_required_routes_use_english():
    for case in range(1, 9):
        for result in scenario(case)["events"]:
            assert_english(result)
