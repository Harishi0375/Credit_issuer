"""Node: fetch the issuer's bonds and their analytics through the MCP server. Plain code, no model."""
import json

from src.graphs.state import BriefState
from src.tools.mcp_client import get_mcp_tools


def parse_tool_result(result):
    """MCP results arrive as text blocks holding JSON. Returns the parsed data
    (a dict, or a list when the tool returned several items)."""
    if isinstance(result, str):
        return json.loads(result)
    items = [json.loads(block["text"]) for block in result if block.get("type") == "text"]
    return items[0] if len(items) == 1 else items


async def gather_market(state: BriefState) -> dict:
    tools = {t.name: t for t in await get_mcp_tools()}
    bonds = parse_tool_result(await tools["list_bonds"].ainvoke({"issuer": state["issuer"]}))
    if isinstance(bonds, dict):          # a single bond comes back as one dict
        bonds = [bonds]
    analytics = []
    for bond in bonds:
        result = await tools["bond_analytics"].ainvoke({"bond_id": bond["bond_id"]})
        analytics.append(parse_tool_result(result))
    print(f"[gather_market] {len(analytics)} bonds analysed")
    return {"bonds": analytics}