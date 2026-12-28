"""Local TF-IDF embedding model with exact cosine search and extractive answers."""

import json
import math
import re
from collections import Counter
from pathlib import Path

from langchain_core.embeddings import Embeddings
from langsmith import traceable

DOCS = json.loads(
    (Path(__file__).resolve().parents[1] / "knowledge_base/policies.json").read_text(
        encoding="utf8"
    )
)


SAFETY = next(doc for doc in DOCS if doc["id"] == "KB-09")


def words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", s.lower()))


class Tfidf(Embeddings):
    def __init__(self, docs: list[str]):
        freq = Counter(token for doc in docs for token in words(doc))
        self.weights = {
            t: 1 + math.log((1 + len(docs)) / (1 + n)) for t, n in freq.items()
        }

    def embed_query(self, text: str) -> list[float]:
        bag = words(text)
        v = [w if t in bag else 0.0 for t, w in self.weights.items()]
        norm = math.sqrt(sum(x * x for x in v)) or 1
        return [x / norm for x in v]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(t) for t in texts]


corpus = [d["terms"] for d in DOCS]
embedding = Tfidf(corpus)
vectors = embedding.embed_documents(corpus)


def public_source(doc: dict) -> dict:
    return {field: doc[field] for field in ("id", "title", "answer")}


@traceable(run_type="retriever", name="Service policies")
def search(query: str) -> list[dict]:
    q = embedding.embed_query(query)
    scores = [sum(a * b for a, b in zip(q, v)) for v in vectors]
    return [
        {**public_source(DOCS[i]), "score": round(scores[i], 3)}
        for i in sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        if scores[i] > 0
    ][:3]


def answer(query: str, hits: list[dict] | None = None) -> tuple[str | None, list[dict]]:
    if hits is None:
        hits = search(query)
    tokens = words(query)
    price = bool(
        tokens
        & words(
            "price cost charge charges fee much quote estimate kitna kitni kharcha shulk कितना कितनी कीमत खर्चा खर्च दाम कितने शुल्क"
        )
    )
    # Require a topic match. A price word or appliance name alone never authorizes a quote.
    if tokens & words(
        "warranty guarantee refunds refund discounts discount insurance tax taxes"
    ):
        return None, []
    if price and tokens & words(
        "repair repairs replace replacement parts labour compressor मरम्मत रिपेयर marammat"
    ):
        return None, [d for d in hits if d["id"] == "KB-10"]
    supported = {
        "KB-01": bool(
            tokens
            & words(
                "inspection diagnostic assessment checking जांच जाँच निरीक्षण jaanch janch"
            )
        ),
        "KB-02": {"ac", "filter"} <= tokens and bool(tokens & {"clean", "cleaning"}),
        "KB-03": bool(tokens & {"washer", "washing"})
        and bool(tokens & {"installation", "install"}),
        "KB-04": not price
        and bool(tokens & words("hours opening slots timings availability समय open")),
        "KB-05": not price and bool(tokens & words("reschedule move बदल बदलना")),
        "KB-06": bool(tokens & words("cancel cancellation रद्द कैंसल")),
        "KB-07": not price
        and bool(tokens & words("prepare preparation present ready")),
        "KB-08": not price
        and bool(tokens & words("categories appliances support service"))
        and not tokens & words("brand tv oven dishwasher"),
        "KB-09": not price and "safety" in tokens,
    }
    for hit in hits:
        if supported.get(hit["id"]) and hit["score"] >= 0.16:
            return hit["answer"], [hit]
    return None, []
