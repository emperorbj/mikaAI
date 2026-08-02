import asyncio

from app.config.settings import get_settings
from app.graph.state import ResearchState
from app.llm.reasoner import synthesize_answer
from app.mcp.firecrawl import firecrawl_scrape
from app.mcp.tavily import tavily_search
from app.planner.planner import plan_research

MAX_FIRECRAWL_URLS = 3


async def planner_node(state: ResearchState) -> dict:
    settings = get_settings()
    plan = await plan_research(state["query"], settings)
    return {"plan": {"use_tavily": plan.use_tavily, "use_firecrawl": plan.use_firecrawl}}


async def tavily_node(state: ResearchState) -> dict:
    settings = get_settings()
    results = await tavily_search(state["query"], max_results=state["max_sources"], settings=settings)
    return {"context": results, "sources": results, "tools_used": ["tavily"]}


async def firecrawl_node(state: ResearchState) -> dict:
    settings = get_settings()
    urls = [item["url"] for item in state["context"]][:MAX_FIRECRAWL_URLS]
    scraped = await asyncio.gather(*(firecrawl_scrape(url, settings) for url in urls))
    return {"context": list(scraped), "sources": list(scraped), "tools_used": ["firecrawl"]}


async def reasoner_node(state: ResearchState) -> dict:
    settings = get_settings()
    result = await synthesize_answer(state["query"], state["context"], settings)
    return {"answer": result.answer, "confidence": result.confidence}


def route_after_planner(state: ResearchState) -> str:
    return "tavily" if state["plan"]["use_tavily"] else "reasoner"


def route_after_tavily(state: ResearchState) -> str:
    if state["plan"]["use_firecrawl"] and state["context"]:
        return "firecrawl"
    return "reasoner"
