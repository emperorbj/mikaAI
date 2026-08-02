from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="The research question to answer")
    max_sources: int = Field(default=5, ge=1, le=20, description="Maximum number of sources to gather")


class Source(BaseModel):
    title: str
    url: str
    provider: str


class ResearchResponse(BaseModel):
    query: str
    answer: str
    sources: list[Source]
    tools_used: list[str]
    execution_time: float
    confidence: float
