"""Small asynchronous client for SearchApi's Google Search endpoint."""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://www.searchapi.io/api/v1/search"


class SearchApiError(RuntimeError):
    """Base exception for SearchApi integration errors."""


class SearchApiConfigurationError(SearchApiError):
    """Raised when required configuration is missing."""


class SearchApiRequestError(SearchApiError):
    """Raised when SearchApi rejects a request or cannot be reached."""


class SearchApiClient:
    """HTTP client with injectable transport for deterministic tests."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout_seconds: float = 20.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key if api_key is not None else os.getenv("SEARCHAPI_API_KEY")
        self._base_url = base_url
        self._timeout_seconds = timeout_seconds
        self._transport = transport

    async def search_google(
        self,
        query: str,
        *,
        location: str | None = None,
        country: str | None = None,
        language: str | None = None,
        page: int = 1,
    ) -> dict[str, Any]:
        """Run a Google search and return a compact, stable result structure."""
        cleaned_query = query.strip() if isinstance(query, str) else ""
        if not cleaned_query:
            raise ValueError("query must contain at least one non-whitespace character")
        if len(cleaned_query) > 400:
            raise ValueError("query must not exceed 400 characters")
        if not 1 <= page <= 3:
            raise ValueError("page must be between 1 and 3")
        if not self._api_key:
            raise SearchApiConfigurationError(
                "Missing SearchApi key. Set the SEARCHAPI_API_KEY environment variable."
            )

        params: dict[str, str | int] = {
            "engine": "google",
            "q": cleaned_query,
            "page": page,
        }
        if location:
            params["location"] = location.strip()
        if country:
            params["gl"] = country.strip().lower()
        if language:
            params["hl"] = language.strip().lower()

        headers = {"Authorization": f"Bearer {self._api_key}"}
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout_seconds,
                transport=self._transport,
            ) as client:
                response = await client.get(self._base_url, params=params, headers=headers)
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException as exc:
            raise SearchApiRequestError("SearchApi request timed out") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 401 or status == 403:
                message = "SearchApi authentication failed. Check your API key and account access."
            elif status == 429:
                message = "SearchApi rate limit reached. Try again later."
            else:
                message = f"SearchApi returned HTTP {status}."
            raise SearchApiRequestError(message) from exc
        except httpx.RequestError as exc:
            raise SearchApiRequestError("Could not connect to SearchApi") from exc
        except ValueError as exc:
            raise SearchApiRequestError("SearchApi returned invalid JSON") from exc

        return self._normalise_response(cleaned_query, payload)

    @staticmethod
    def _normalise_response(query: str, payload: Any) -> dict[str, Any]:
        """Keep tool output concise and predictable for downstream AI clients."""
        if not isinstance(payload, dict):
            raise SearchApiRequestError("SearchApi returned an unexpected response format")

        raw_results = payload.get("organic_results", [])
        if not isinstance(raw_results, list):
            raw_results = []

        results: list[dict[str, Any]] = []
        for item in raw_results[:10]:
            if not isinstance(item, dict):
                continue
            results.append(
                {
                    "position": item.get("position"),
                    "title": item.get("title"),
                    "url": item.get("link"),
                    "source": item.get("source"),
                    "domain": item.get("domain"),
                    "snippet": item.get("snippet"),
                    "date": item.get("date"),
                }
            )

        metadata = payload.get("search_metadata")
        information = payload.get("search_information")
        metadata = metadata if isinstance(metadata, dict) else {}
        information = information if isinstance(information, dict) else {}

        return {
            "query": query,
            "search_id": metadata.get("id"),
            "status": metadata.get("status"),
            "total_results": information.get("total_results"),
            "results_count": len(results),
            "results": results,
        }
