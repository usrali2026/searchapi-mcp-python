from __future__ import annotations

import asyncio

import httpx
import pytest

from searchapi_mcp.client import (
    SearchApiClient,
    SearchApiConfigurationError,
    SearchApiRequestError,
)

SAMPLE_RESPONSE = {
    "search_metadata": {"id": "search_test123", "status": "Success"},
    "search_information": {"total_results": 1234},
    "organic_results": [
        {
            "position": 1,
            "title": "Python documentation",
            "link": "https://docs.python.org/3/",
            "source": "Python.org",
            "domain": "python.org",
            "snippet": "Official Python documentation.",
            "date": None,
        }
    ],
}


def test_search_google_normalises_response_and_sends_expected_parameters() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    client = SearchApiClient(
        "test-key",
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(
        client.search_google(
            "  Python async  ",
            location="Luxembourg",
            country="LU",
            language="EN",
            page=2,
        )
    )

    request_url = str(captured["url"])
    assert "q=Python+async" in request_url
    assert "location=Luxembourg" in request_url
    assert "gl=lu" in request_url
    assert "hl=en" in request_url
    assert "page=2" in request_url
    assert captured["auth"] == "Bearer test-key"
    assert result["search_id"] == "search_test123"
    assert result["total_results"] == 1234
    assert result["results"][0]["url"] == "https://docs.python.org/3/"


def test_empty_query_is_rejected_before_network_call() -> None:
    client = SearchApiClient("test-key")
    with pytest.raises(ValueError, match="query"):
        asyncio.run(client.search_google("   "))


def test_page_range_is_validated() -> None:
    client = SearchApiClient("test-key")
    with pytest.raises(ValueError, match="page"):
        asyncio.run(client.search_google("python", page=4))


def test_missing_api_key_is_reported() -> None:
    client = SearchApiClient(api_key="")
    with pytest.raises(SearchApiConfigurationError, match="SEARCHAPI_API_KEY"):
        asyncio.run(client.search_google("python"))


def test_http_401_is_mapped_to_safe_error_message() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid key"})

    client = SearchApiClient("bad-key", transport=httpx.MockTransport(handler))
    with pytest.raises(SearchApiRequestError, match="authentication failed"):
        asyncio.run(client.search_google("python"))


def test_http_429_is_mapped_to_rate_limit_message() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "rate limit"})

    client = SearchApiClient("test-key", transport=httpx.MockTransport(handler))
    with pytest.raises(SearchApiRequestError, match="rate limit"):
        asyncio.run(client.search_google("python"))


def test_non_json_response_is_reported() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not-json")

    client = SearchApiClient("test-key", transport=httpx.MockTransport(handler))
    with pytest.raises(SearchApiRequestError, match="invalid JSON"):
        asyncio.run(client.search_google("python"))
