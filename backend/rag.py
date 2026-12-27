"""Local TF-IDF embedding model with exact cosine search and extractive answers."""

import re, json, math
from pathlib import Path
from collections import Counter
from langchain_core.embeddings import Embeddings
from langsmith import traceable

DOCS = json.loads(
    (Path(__file__).resolve().parents[1] / "knowledge_base/policies.json").read_text(
        encoding="utf8"
    )
)


def words(s):
    return set(re.findall(r"[a-z0-9]+|[\u0900-\u097f]+", s.lower()))


class Tfidf(Embeddings):
    def __init__(self, docs):
        freq = Counter(token for doc in docs for token in words(doc))
        self.weights = {
            t: 1 + math.log((1 + len(docs)) / (1 + n)) for t, n in freq.items()
        }

    def embed_query(self, text):
        bag = words(text)
        v = [w if t in bag else 0.0 for t, w in self.weights.items()]
        norm = math.sqrt(sum(x * x for x in v)) or 1
        return [x / norm for x in v]

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


corpus = [d["terms"] for d in DOCS]
embedding = Tfidf(corpus)
vectors = embedding.embed_documents(corpus)


@traceable(run_type="retriever", name="Service policies")
def search(query: str):
    q = embedding.embed_query(query)
    scores = [sum(a * b for a, b in zip(q, v)) for v in vectors]
    return [
        {**DOCS[i], "score": round(scores[i], 3)}
        for i in sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        if scores[i] > 0
    ][:3]


def answer(query):
    hits = search(query)
    tokens = words(query)
    price = bool(
        tokens
        & words(
            "price cost charge charges fee much quote estimate kitna कितना कीमत खर्चा दाम कितने"
        )
    )
    # Require a topic match. A price word or appliance name alone never authorizes a quote.
    if tokens & words(
        "warranty guarantee refunds refund discounts discount insurance tax taxes"
    ) or (
        price
        and tokens & words("repair repairs replace replacement parts labour compressor")
    ):
        return None, [d for d in hits if d["id"] == "KB-10"]
    allowed = [
        bool(
            tokens & words("inspection diagnostic assessment checking जांच जाँच निरीक्षण")
        ),
        {"ac", "filter"} <= tokens and bool(tokens & {"clean", "cleaning"}),
        bool(tokens & {"washer", "washing"})
        and bool(tokens & {"installation", "install"}),
        not price
        and bool(tokens & words("hours opening slots timings availability समय open")),
        not price and bool(tokens & words("reschedule move बदल बदलना")),
        bool(tokens & words("cancel cancellation रद्द कैंसल")),
        not price and bool(tokens & words("prepare preparation present ready")),
        not price
        and bool(tokens & words("categories appliances support service"))
        and not bool(
            tokens & words("warranty guarantee refund brand tv oven dishwasher")
        ),
        not price and "safety" in tokens,
        False,
    ]
    for d in hits:
        if allowed[int(d["id"][-2:]) - 1] and d["score"] >= 0.16:
            return d["answer"], [d]
    return None, [d for d in hits if d["id"] == "KB-10"]
