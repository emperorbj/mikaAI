import operator
from typing import Annotated, TypedDict


class ResearchState(TypedDict):
    query: str
    max_sources: int
    plan: dict
    context: Annotated[list[dict], operator.add]
    answer: str
    sources: Annotated[list[dict], operator.add]
    tools_used: Annotated[list[str], operator.add]
    confidence: float
