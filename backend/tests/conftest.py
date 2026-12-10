import os
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Fixed, small limits so the tests can hit them quickly. Set before app import.
os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")
os.environ["ENVIRONMENT"] = "development"
os.environ["RATE_LIMIT_PER_MINUTE"] = "5"
os.environ["RATE_LIMIT_PER_HOUR"] = "30"
os.environ["RATE_LIMIT_PER_DAY"] = "100"
os.environ["MAX_REQUEST_BYTES"] = "32768"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGSMITH_TRACING"] = "false"

import app.main as app_module  # noqa: E402


class FakeDelta:
    def __init__(self, delta):
        self.delta = delta


class FakeLLM:
    """Streams a scripted answer, or raises a scripted error."""

    def __init__(self):
        self.answer = "The outage lasted 27 minutes [1]."
        self.error = None
        self.calls = 0
        self.prompts = []

    async def astream_complete(self, prompt):
        self.calls += 1
        self.prompts.append(prompt)
        if self.error:
            raise self.error

        async def generator():
            for word in self.answer.split(" "):
                yield FakeDelta(word + " ")

        return generator()


class FakeRetriever:
    def __init__(self):
        self.queries = []

    URL = "https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/"

    def retrieve_and_rerank(self, query, trace=None):
        self.queries.append(query)
        if trace is not None:
            hit = {"chunk_id": "july-2019-000", "title": "Details of the Cloudflare outage on July 2, 2019",
                   "section": "Introduction", "date": "2019-07-12", "url": self.URL}
            trace["vector"] = [{**hit, "score": 0.81}]
            trace["bm25"] = [{**hit, "score": 21.5}]
            trace["reranked"] = [{**hit, "score": 0.97, "hybrid_rank": 1, "rrf_score": 0.0413, "selected": True}]
            trace["timings_ms"].update(vector=30, bm25=5, rerank=900)
        return [{
            "payload": {
                "text": "On July 2, 2019 a WAF rule caused CPU exhaustion for 27 minutes.",
                "doc_id": "details-of-the-cloudflare-outage-on-july-2-2019",
                "title": "Details of the Cloudflare outage on July 2, 2019",
                "source_url": self.URL,
                "section_heading": "Introduction",
            }
        }]


@pytest.fixture
def fake_llm(monkeypatch):
    llm = FakeLLM()
    monkeypatch.setattr(app_module, "llm", llm)
    return llm


@pytest.fixture
def fake_retriever():
    return FakeRetriever()


@pytest.fixture
def client(monkeypatch, fake_llm, fake_retriever):
    from fastapi.testclient import TestClient

    async def fake_get_retriever():
        return fake_retriever

    async def no_rewrite(question, history):
        return question

    monkeypatch.setattr(app_module, "get_retriever", fake_get_retriever)
    monkeypatch.setattr(app_module, "rewrite_query", no_rewrite)
    # Fresh limiter state for every test.
    app_module.rate_limiter._clients.clear()
    app_module.rate_limiter._global.clear()
    app_module.concurrency._leases.clear()
    return TestClient(app_module.app, raise_server_exceptions=False)
