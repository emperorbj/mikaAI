# Research Agent API Plan

## Project Goal

Build a production-ready AI Research API that:

-   Accepts a research question
-   Plans the research strategy
-   Chooses the appropriate MCP tools
-   Collects evidence
-   Synthesizes the information
-   Returns a structured JSON response

Everything is exposed through FastAPI.

------------------------------------------------------------------------

## Tech Stack

``` text
FastAPI

↓

LangGraph (Workflow Orchestrator)

↓

LangChain
    • LLM
    • Prompt Templates
    • Structured Output

↓

MCP Clients
    • Tavily
    • Firecrawl
    • MDN
    • AWS Knowledge

↓

JSON Response
```

------------------------------------------------------------------------

## Folder Structure

``` text

app/
│
├── api/
│   ├── routes.py
│   └── dependencies.py
│
├── graph/
│   ├── workflow.py
│   ├── state.py
│   └── nodes.py
│
├── planner/
│   └── planner.py
│
├── mcp/
│   ├── tavily.py
│   ├── firecrawl.py
│   ├── mdn.py
│   └── aws.py
│
├── llm/
│   ├── prompts.py
│   └── reasoner.py
│
├── schemas/
├── services/
├── config/
└── main.py
```

------------------------------------------------------------------------

## API Endpoints

### `POST /research`

**Request**

``` json
{
  "query": "Compare LangGraph and CrewAI",
  "max_sources": 5
}
```

**Response**

``` json
{
  "query": "Compare LangGraph and CrewAI",
  "answer": "...",
  "sources": [
    {
      "title": "...",
      "url": "...",
      "provider": "tavily"
    }
  ],
  "tools_used": [
    "tavily",
    "firecrawl"
  ],
  "execution_time": 3.9,
  "confidence": 0.91
}
```

### `GET /health`

Health check endpoint.

### `GET /tools`

Returns available MCP tools.

``` json
[
  "tavily",
  "firecrawl",
  "mdn",
  "aws"
]
```

------------------------------------------------------------------------

## LangGraph Workflow

``` text
                START
                  │
                  ▼
         Planner Node
                  │
      ┌───────────┼─────────────┐
      ▼           ▼             ▼
   Tavily       MDN          AWS Docs
      │           │             │
      └───────────┴─────────────┘
                  │
                  ▼
      Firecrawl (if needed)
                  │
                  ▼
         Context Merger
                  │
                  ▼
        LLM Reasoner
                  │
                  ▼
      Response Formatter
                  │
                  ▼
                 END
```

------------------------------------------------------------------------

## State Object

``` python
class ResearchState(TypedDict):
    query: str
    plan: dict
    context: list
    answer: str
    sources: list
    tools_used: list
    confidence: float
```

------------------------------------------------------------------------

## Node Responsibilities

### 1. Planner

Determines which MCP tools are required.

Example output:

``` json
{
  "use_tavily": true,
  "use_firecrawl": true,
  "use_mdn": false,
  "use_aws": false
}
```

The planner never answers the question.

------------------------------------------------------------------------

### 2. Tool Nodes

#### Tavily

Returns:

-   Search results
-   URLs
-   Snippets

#### Firecrawl

Receives URLs and returns:

-   Clean page content
-   Metadata

#### MDN

Returns:

-   JavaScript documentation
-   CSS documentation
-   HTML documentation
-   Web API documentation

#### AWS Knowledge

Returns:

-   AWS documentation
-   Best practices
-   Architecture guidance

------------------------------------------------------------------------

## Context Merger

Normalize all tool responses into a common structure.

``` python
[
    {
        "source": "tavily",
        "url": "...",
        "content": "..."
    },
    {
        "source": "mdn",
        "url": "...",
        "content": "..."
    }
]
```

------------------------------------------------------------------------

## Reasoner

Input:

-   User question
-   Normalized context

Responsibilities:

-   Generate the final answer
-   Reference supporting sources

The LLM never performs searches directly.

------------------------------------------------------------------------

## Response Formatter

Return structured JSON only.

Example:

``` json
{
  "answer": "...",
  "sources": [...],
  "tool_calls": [...],
  "confidence": 0.95
}
```

------------------------------------------------------------------------

## MCP Tool Selection Logic

  Query                              Tools
  ---------------------------------- ------------------------
  Latest AI startups                 Tavily → Firecrawl
  Explain CSS Grid                   MDN
  How does Lambda pricing work?      AWS Knowledge
  Compare React vs Vue               Tavily → Firecrawl
  Explain EventBridge architecture   AWS Knowledge + Tavily
  Latest FastAPI release             Tavily
