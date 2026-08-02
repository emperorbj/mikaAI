from functools import lru_cache

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.graph.nodes import (
    firecrawl_node,
    planner_node,
    reasoner_node,
    route_after_planner,
    route_after_tavily,
    tavily_node,
)
from app.graph.state import ResearchState


@lru_cache
def get_graph() -> CompiledStateGraph:
    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_node)
    graph.add_node("tavily", tavily_node)
    graph.add_node("firecrawl", firecrawl_node)
    graph.add_node("reasoner", reasoner_node)

    graph.add_edge(START, "planner")
    graph.add_conditional_edges("planner", route_after_planner)
    graph.add_conditional_edges("tavily", route_after_tavily)
    graph.add_edge("firecrawl", "reasoner")
    graph.add_edge("reasoner", END)

    return graph.compile()
