import asyncio

import httpx
import numpy as np

from app.core.config import settings
from app.legal.retrieval import analyze_query, search_supabase


def test_supabase_retrieval_uses_secret_apikey_without_bearer(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_secret_key", "sb_secret_test_key")

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=[])

    class FakeEmbedder:
        strong_threshold = 0.48

        def embed(self, texts):
            return np.zeros((len(texts), 384), dtype=np.float32)

    result = asyncio.run(
        search_supabase(
            analyze_query("bail application"),
            limit=5,
            embedder=FakeEmbedder(),
            transport=httpx.MockTransport(handler),
        )
    )

    assert result is not None
    assert len(requests) == 2
    assert any("search_legal_chunks_lexical" in str(r.url) for r in requests)
    assert any("match_legal_chunks" in str(r.url) for r in requests)

    for request in requests:
        assert request.headers["apikey"] == "sb_secret_test_key"
        assert "authorization" not in request.headers
