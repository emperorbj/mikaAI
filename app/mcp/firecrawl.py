import json

from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config.settings import Settings

FIRECRAWL_SCRAPE_TOOL = "firecrawl_scrape"


def _build_client(settings: Settings) -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "firecrawl": {
                "transport": "streamable_http",
                "url": f"https://mcp.firecrawl.dev/{settings.firecrawl_api_key}/v2/mcp",
            }
        }
    )


async def firecrawl_scrape(url: str, settings: Settings) -> dict:
    """Fetch clean page content for a single URL via Firecrawl's MCP server."""
    client = _build_client(settings)
    tools = await client.get_tools()
    scrape_tool = next(t for t in tools if t.name == FIRECRAWL_SCRAPE_TOOL)

    content_blocks = await scrape_tool.ainvoke({"url": url, "formats": ["markdown"]})
    payload = json.loads(content_blocks[0]["text"])

    return {
        "title": payload["metadata"].get("title", url),
        "url": url,
        "content": payload["markdown"],
        "provider": "firecrawl",
    }
