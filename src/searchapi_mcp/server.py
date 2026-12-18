"""MCP server exposing SearchApi to MCP-compatible AI clients."""

from __future__ import annotations

import logging
import os
from typing import Any

from mcp.server import MCPServer

from searchapi_mcp.client import (
    SearchApiClient,
    SearchApiConfigurationError,
    SearchApiError,
)

logger = logging.getLogger(__name__)
mcp = MCPServer("SearchApi", log_level="WARNING")


def _client() -> SearchApiClient:
    return SearchApiClient(api_key=os.getenv("SEARCHAPI_API_KEY"))


@mcp.tool()
async def search_google(
    query: str,
    location: str | None = None,
    country: str | None = None,
    language: str | None = None,
    page: int = 1,
) -> dict[str, Any]:
    """Search Google through SearchApi and return organic results.

    Args:
        query: Search terms, optionally including Google operators such as site: or intitle:.
        location: Optional SearchApi location, e.g. "Luxembourg" or "Paris,France".
        country: Optional two-letter Google country code, e.g. "lu", "fr", or "us".
        language: Optional two-letter Google interface language, e.g. "en" or "fr".
        page: Google results page, from 1 to 3. Each page contains up to 10 organic results.
    """
    try:
        return await _client().search_google(
            query,
            location=location,
            country=country,
            language=language,
            page=page,
        )
    except SearchApiConfigurationError as exc:
        logger.error("SearchApi configuration error: %s", exc)
        raise
    except SearchApiError as exc:
        logger.warning("SearchApi request failed: %s", exc)
        raise


def main() -> None:
    """Start the MCP server over stdio (the default local MCP transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
