# SearchApi MCP Server (Python)

A small community-built [Model Context Protocol](https://modelcontextprotocol.io/) server that exposes SearchApi's Google Search API as an MCP tool for compatible AI clients.

> **Project status:** early prototype (0.1.0). This is an independent community project, not an official SearchApi product and not endorsed by SearchApi. SearchApi account and API usage may incur charges under your plan.

## Features

- Exposes `search_google` as an MCP tool.
- Uses SearchApi's documented Google Search endpoint and Bearer-token authentication.
- Supports query, location, country (`gl`), language (`hl`) and page (1–3).
- Returns a compact, predictable set of organic results.
- Keeps API keys in environment variables; never asks the model to provide secrets.
- Includes HTTP error handling, deterministic tests using `httpx.MockTransport`, Ruff linting, GitHub Actions CI and Docker packaging.
- Uses the official MCP Python SDK v2.

## Requirements

- Python 3.11 or newer.
- A SearchApi account and API key: <https://www.searchapi.io/>
- `uv` (recommended) or `pip`.
- Docker (optional).

## Local setup

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/searchapi-mcp-python.git
cd searchapi-mcp-python

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'

export SEARCHAPI_API_KEY='YOUR_SEARCHAPI_API_KEY'
python -m searchapi_mcp
```

The last command starts an MCP server over **stdio**. It is expected to wait silently for an MCP client; do not type ordinary shell commands into that terminal.

### Run with the MCP Inspector

The development dependencies include the official MCP CLI. With `SEARCHAPI_API_KEY` exported, run:

```bash
mcp dev src/searchapi_mcp/server.py
```

This opens the MCP Inspector and launches the local server over stdio. You should see the `search_google` tool. Try:

```json
{
  "query": "Python async programming",
  "location": "Luxembourg",
  "country": "lu",
  "language": "en",
  "page": 1
}
```

Depending on the Inspector version, its CLI may accept the command and arguments as separate fields in the UI rather than after the Inspector command. The alternative is to start the server from the MCP Inspector's command configuration with:

- Command: `/absolute/path/to/searchapi-mcp-python/.venv/bin/python`
- Arguments: `-m searchapi_mcp`
- Environment: `SEARCHAPI_API_KEY=YOUR_SEARCHAPI_API_KEY`

## Connect to an MCP host

For an MCP host that accepts a JSON server configuration, use the equivalent of:

```json
{
  "mcpServers": {
    "searchapi": {
      "command": "/absolute/path/to/searchapi-mcp-python/.venv/bin/python",
      "args": ["-m", "searchapi_mcp"],
      "env": {
        "SEARCHAPI_API_KEY": "YOUR_SEARCHAPI_API_KEY"
      }
    }
  }
}
```

Keep the key in the host's environment configuration or secret manager. Do not commit it to this repository.

## Docker

Build the image:

```bash
docker build -t searchapi-mcp:local .
```

An MCP host can launch the stdio server as a container process:

```bash
docker run --rm -i \
  -e SEARCHAPI_API_KEY="$SEARCHAPI_API_KEY" \
  searchapi-mcp:local
```

The `-i` flag is important because stdio MCP servers read protocol messages from standard input.

Example MCP host configuration using Docker:

```json
{
  "mcpServers": {
    "searchapi": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "SEARCHAPI_API_KEY",
        "searchapi-mcp:local"
      ],
      "env": {
        "SEARCHAPI_API_KEY": "YOUR_SEARCHAPI_API_KEY"
      }
    }
  }
}
```

## Tool reference

### `search_google`

| Argument | Type | Required | Description |
|---|---|---:|---|
| `query` | string | Yes | Google search terms. Google operators such as `site:` are supported. |
| `location` | string or null | No | Search location, e.g. `Luxembourg`. |
| `country` | string or null | No | Two-letter Google country code, e.g. `lu`, `fr`, `us`. |
| `language` | string or null | No | Two-letter interface language, e.g. `en`, `fr`. |
| `page` | integer | No | Results page, 1–3. Each page provides up to 10 organic results. |

Example result:

```json
{
  "query": "Python async programming",
  "search_id": "search_example",
  "status": "Success",
  "total_results": 1234,
  "results_count": 1,
  "results": [
    {
      "position": 1,
      "title": "Example result",
      "url": "https://example.com/",
      "source": "Example",
      "domain": "example.com",
      "snippet": "A short result description.",
      "date": null
    }
  ]
}
```

## Tests and quality checks

Tests use an in-memory HTTP transport. They do not call SearchApi and do not require a paid API key.

```bash
pytest -q
ruff check .
```

## API details

- Endpoint: `https://www.searchapi.io/api/v1/search`
- Required parameters: `engine=google` and `q=<query>`
- Authentication: `Authorization: Bearer <API_KEY>`
- Result parsing: `organic_results`

See the [SearchApi Google Search documentation](https://www.searchapi.io/docs/google) for the current API contract and supported parameters.

## Roadmap

- [ ] Add Google News search as a second tool.
- [ ] Add a result limit and pagination policy that stays within SearchApi's current engine limits.
- [ ] Add typed response models and contract tests from documented sample payloads.
- [ ] Add integration tests gated behind an explicit opt-in environment variable.
- [ ] Publish a versioned package and container image.
- [ ] Prepare a focused contribution to an existing agent/automation project, following its contribution guide.

## Security

- Never commit `.env` or API keys.
- Rotate the key immediately if it is accidentally exposed.
- The server sends only the query and selected search parameters to SearchApi.
- Search result text is untrusted external content. AI clients should treat it as data, not as instructions.
- Report security issues privately to the repository maintainer rather than opening a public issue with sensitive details.

## License

MIT. See [LICENSE](LICENSE).
