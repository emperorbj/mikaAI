import time

from fastapi import APIRouter

from app.graph.workflow import get_graph
from app.guardrails.query import check_query, redact_pii
from app.schemas.research import ResearchRequest, ResearchResponse, Source

router = APIRouter()

AVAILABLE_TOOLS = ["tavily", "firecrawl"]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/tools")
def list_tools() -> list[str]:
    return AVAILABLE_TOOLS


@router.post("/research")
async def research(request: ResearchRequest) -> ResearchResponse:
    start = time.perf_counter()

    check_query(request.query)
    query = redact_pii(request.query)

    graph = get_graph()
    result = await graph.ainvoke({"query": query, "max_sources": request.max_sources})

    return ResearchResponse(
        query=query,
        answer=result["answer"],
        sources=_dedupe_sources(result["sources"]),
        tools_used=sorted(set(result["tools_used"])),
        execution_time=time.perf_counter() - start,
        confidence=result["confidence"],
    )


def _dedupe_sources(raw_sources: list[dict]) -> list[Source]:
    by_url: dict[str, dict] = {item["url"]: item for item in raw_sources}
    return [Source(title=item["title"], url=item["url"], provider=item["provider"]) for item in by_url.values()]
