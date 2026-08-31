# mikaAI — Research Agent API

A production-style research API built with **FastAPI** and **LangGraph**. Send it a question, and it plans a research strategy, calls external tools over the **Model Context Protocol (MCP)** to gather evidence, synthesizes an answer with an LLM, and returns a structured JSON response with sources and a confidence score.

## Overview

`POST /research` runs a query through an agentic pipeline:

0. **Guardrail** — the query is checked for prompt injection, jailbreak attempts, violent content, and profanity (rejected with `400` if any are found), and any PII (emails, credit cards, IPs, MAC addresses, URLs) is redacted before it goes any further.
1. **Plan** — an LLM decides which tools are actually needed for this query (a math question needs none; a "compare X vs Y" question needs a live web search).
2. **Gather** — conditionally calls **Tavily** (web search) and **Firecrawl** (full-page scraping) via their remote MCP servers.
3. **Reason** — an LLM synthesizes an answer from the gathered context, grounded in retrieved sources, with a self-reported confidence score.
4. **Format** — sources are deduplicated and shaped into a clean JSON response.

Everything is orchestrated as a **LangGraph** state machine, so tools only run when the planner decides they're needed — a factual/trivial question skips external calls entirely.

## Architecture

```mermaid
flowchart TD
    Start([POST /research]) --> Guardrail{"Guardrail Check<br/>injection / jailbreak / violence / profanity"}
    Guardrail -->|blocked| Reject([400 response])
    Guardrail -->|passed, PII redacted| Planner["Planner Node<br/>LLM decides which tools to use"]
    Planner -->|use_tavily| Tavily["Tavily Node<br/>web search via MCP"]
    Planner -->|skip| Reasoner
    Tavily -->|use_firecrawl and results found| Firecrawl["Firecrawl Node<br/>scrape top URLs via MCP"]
    Tavily -->|skip| Reasoner
    Firecrawl --> Reasoner["Reasoner Node<br/>LLM synthesizes answer + confidence"]
    Reasoner --> Formatter["Response Formatter<br/>dedupe sources, build ResearchResponse"]
    Formatter --> End([JSON Response])
```

## Tech Stack

| Layer               | Technology                                    |
| -------------------- | ---------------------------------------------- |
| API framework         | FastAPI                                        |
| Orchestration          | LangGraph                                      |
| LLM framework          | LangChain (`langchain-openai`)                 |
| LLM provider           | OpenAI (`gpt-5.6-luna`)                        |
| Tool protocol           | MCP (Model Context Protocol) via `langchain-mcp-adapters` |
| Web search              | Tavily — remote MCP server                     |
| Web scraping            | Firecrawl — remote MCP server                  |
| Config / secrets         | `pydantic-settings`                            |
| Input guardrails          | Regex (injection/jailbreak/violence) + `alt-profanity-check` + LangChain's PII detection |
| Package manager           | `uv`                                            |

## Project Structure

```text
app/
├── api/
│   ├── dependencies.py   # shared FastAPI dependency injection (Settings)
│   └── routes.py         # /health, /tools, /research
├── config/
│   └── settings.py       # typed env-var config (pydantic-settings)
├── graph/
│   ├── state.py           # ResearchState (LangGraph working memory)
│   ├── nodes.py           # planner / tavily / firecrawl / reasoner node functions
│   └── workflow.py        # compiles the StateGraph
├── guardrails/
│   └── query.py           # injection/jailbreak/violence/profanity checks + PII redaction
├── llm/
│   ├── prompts.py         # reasoner system prompt + context formatting
│   └── reasoner.py        # LLM answer synthesis with structured output
├── mcp/
│   ├── tavily.py           # Tavily MCP client + result normalization
│   └── firecrawl.py        # Firecrawl MCP client + result normalization
├── planner/
│   └── planner.py          # LLM tool-selection with structured output
├── schemas/
│   └── research.py         # public API request/response models
└── main.py                 # FastAPI app entrypoint

Dockerfile                  # container build (multi-layer, cached deps, uv-based)
```

## Getting Started

### Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) for dependency management
- API keys: OpenAI, Tavily, Firecrawl

### Setup

```bash
git clone https://github.com/emperorbj/mikaAI.git
cd mikaAI

cp .env.example .env
# fill in OPENAI_API_KEY, TAVILY_API_KEY, FIRECRAWL_API_KEY in .env

uv sync
uv run fastapi dev app/main.py --port 8000
```

Visit `http://127.0.0.1:8000/docs` for interactive API docs.

### Run with Docker (optional, local)

```bash
docker build -t mikaai-test .
docker run --rm --env-file .env -e PORT=8000 -p 8000:8000 mikaai-test
```

`--env-file .env` injects your keys as real runtime environment variables — `.env` itself is excluded from the image via `.dockerignore` and never baked into a layer.

## API Reference

### `GET /health`

```json
{ "status": "ok" }
```

### `GET /tools`

```json
["tavily", "firecrawl"]
```

### `POST /research`

**Request**

```json
{
  "query": "Compare LangGraph and CrewAI",
  "max_sources": 5
}
```

`max_sources` is optional (default `5`, must be between `1` and `20`).

**Response**

```json
{
  "query": "Compare LangGraph and CrewAI",
  "answer": "...",
  "sources": [
    { "title": "...", "url": "...", "provider": "tavily" }
  ],
  "tools_used": ["firecrawl", "tavily"],
  "execution_time": 8.42,
  "confidence": 0.91
}
```

Queries that don't need external research (e.g. "What is 2 + 2?") skip the tool calls entirely — `tools_used` comes back empty and the response returns almost instantly.

Queries containing PII (emails, credit cards, IPs, MAC addresses, URLs) have that PII redacted before processing — the redacted version is what's echoed back in `query` and used throughout the pipeline. Queries containing prompt injection, jailbreak attempts, violent content, or profanity are rejected:

```json
// 400 Bad Request
{ "detail": "Query contains a disallowed instruction-like pattern." }
```

```bash
curl -X POST http://127.0.0.1:8000/research \
  -H "Content-Type: application/json" \
  -d '{"query": "Compare LangGraph and CrewAI", "max_sources": 5}'
```

## Configuration

All configuration is environment-based (see `.env.example`):

| Variable            | Required | Description                          |
| -------------------- | -------- | ------------------------------------- |
| `OPENAI_API_KEY`      | Yes      | Used by the Planner and Reasoner LLM calls |
| `TAVILY_API_KEY`       | Yes      | Web search via Tavily's MCP server    |
| `FIRECRAWL_API_KEY`     | Yes      | Page scraping via Firecrawl's MCP server |
| `APP_ENV`               | No       | `development` / `production`          |
| `LOG_LEVEL`             | No       | Defaults to `INFO`                    |

## Deployment

Deployed as a Docker container (e.g. [Render](https://render.com)):

- Render auto-detects the root `Dockerfile` when you create a new **Web Service** from this repo (Runtime: **Docker**) — no separate build/start commands needed, it builds and runs the image as-is.
- **Health check path:** `/health`
- Set `OPENAI_API_KEY`, `TAVILY_API_KEY`, `FIRECRAWL_API_KEY` as environment variables in the hosting dashboard — never commit `.env`. Render injects `$PORT` automatically at runtime; the `CMD` in the `Dockerfile` already reads it.

## Roadmap

- [ ] MDN documentation MCP tool (JS/CSS/HTML/Web API reference)
- [ ] AWS Knowledge MCP tool (AWS docs and best practices)
- [ ] Parallel multi-source fan-out once additional tool providers are added
