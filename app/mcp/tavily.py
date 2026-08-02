import json

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config.settings import Settings

TAVILY_SEARCH_TOOL = "tavily_search"


def _build_client(settings: Settings) -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "tavily": {
                "transport": "streamable_http",
                "url": f"https://mcp.tavily.com/mcp/?tavilyApiKey={settings.tavily_api_key}",
            }
        }
    )


async def tavily_search(query: str, max_results: int, settings: Settings) -> list[dict]:
    """Search the web via Tavily's MCP server, normalized to our context shape."""
    client = _build_client(settings)
    tools = await client.get_tools()
    search_tool = next(t for t in tools if t.name == TAVILY_SEARCH_TOOL)

    content_blocks = await search_tool.ainvoke({"query": query, "max_results": max_results})
    payload = json.loads(content_blocks[0]["text"])

    return [
        {
            "title": result["title"],
            "url": result["url"],
            "content": result["content"],
            "provider": "tavily",
        }
        for result in payload["results"]
    ]
