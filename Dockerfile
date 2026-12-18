FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 appuser

USER appuser

# MCP stdio uses stdin/stdout. Keep this container interactive (-i) when launched.
ENTRYPOINT ["python", "-m", "searchapi_mcp"]
