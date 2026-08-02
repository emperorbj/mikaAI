from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.config.settings import Settings

PLANNER_MODEL = "gpt-5.6-luna"

PLANNER_SYSTEM_PROMPT = (
    "You are a research planner. Decide which tools are needed to gather enough "
    "information to answer the user's research question well. Do not answer the "
    "question yourself — you only decide which tools to use."
)


class ResearchPlan(BaseModel):
    use_tavily: bool = Field(..., description="Live web search for current or general information")
    use_firecrawl: bool = Field(
        ..., description="Scrape full page content from top search results for more depth than snippets alone"
    )


async def plan_research(query: str, settings: Settings) -> ResearchPlan:
    llm = ChatOpenAI(model=PLANNER_MODEL, api_key=settings.openai_api_key)
    planner = llm.with_structured_output(ResearchPlan)
    return await planner.ainvoke(
        [
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ]
    )
