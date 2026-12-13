"""MCP server exposing a HomeBox inventory, read-only.

Four tools: homebox_search, homebox_get, homebox_locations, homebox_tags.
Nothing here writes: the client can only send GET. Ids are checked against an
allowlist before they go into a request path, so none can reach another endpoint.

Errors meant for the model are raised as ToolError: mcp 2 hides the message of any
other exception behind a generic "Error executing tool".
"""

from __future__ import annotations

import re
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, client

mcp = MCPServer("homebox", version=__version__)

MAX_RESULTS = 50
_ID = re.compile(r"[A-Za-z0-9-]+")


def _check_id(value: str, name: str) -> None:
    if not _ID.fullmatch(value or ""):
        raise ToolError(f"invalid {name}: {value!r}")


def _path_text(path: list[dict]) -> str:
    return " > ".join(p.get("name", "?") for p in path)


def _parent_chain(summary: dict) -> str:
    """Location path from the nested ``parent`` summaries, outermost first."""
    names = []
    node = summary.get("parent")
    while node:
        names.append(node.get("name", "?"))
        node = node.get("parent")
    return " > ".join(reversed(names))


def _field_value(f: dict) -> Any:
    kind = f.get("type")
    if kind == "number":
        return f.get("numberValue")
    if kind == "boolean":
        return f.get("booleanValue")
    return f.get("textValue")


def _compact_summary(s: dict) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": s.get("id"),
        "name": s.get("name"),
        "type": (s.get("entityType") or {}).get("name"),
        "location": _parent_chain(s),
        "quantity": s.get("quantity"),
    }
    if s.get("description"):
        out["description"] = s["description"]
    if s.get("tags"):
        out["tags"] = [t.get("name") for t in s["tags"]]
    if s.get("archived"):
        out["archived"] = True
    return out


@mcp.tool()
def homebox_search(query: str, limit: int = 20) -> dict[str, Any]:
    """Search items and locations by text (name, description and other fields).

    Use this to answer "where is X?": each result has a ``location`` path,
    outermost first. Returns {total, results: [{id, name, type, location,
    quantity, ...}]}; ``total`` can exceed the results shown.
    """
    if not query.strip():
        raise ToolError("query is empty")
    limit = max(1, min(limit, MAX_RESULTS))
    page = client.get_client().get("entities", {"q": query.strip(), "pageSize": limit, "page": 1})
    items = page.get("items") or []
    return {"total": page.get("total", len(items)), "results": [_compact_summary(i) for i in items]}


@mcp.tool()
def homebox_get(entity_id: str) -> dict[str, Any]:
    """Get one item or location by id, with its full location path.

    Returns the HomeBox record trimmed to useful fields, plus ``path``
    (outermost location first, ending with the entity itself).
    """
    _check_id(entity_id, "entity_id")
    c = client.get_client()
    e = c.get(f"entities/{entity_id}")
    path = c.get(f"entities/{entity_id}/path")
    keep = (
        "id", "name", "description", "quantity", "manufacturer", "modelNumber",
        "serialNumber", "notes", "purchaseDate", "purchaseFrom", "warrantyExpires",
        "archived", "assetId",
    )  # fmt: skip
    out: dict[str, Any] = {k: e[k] for k in keep if e.get(k) not in (None, "", [])}
    out["type"] = (e.get("entityType") or {}).get("name")
    out["path"] = _path_text(path)
    if e.get("tags"):
        out["tags"] = [t.get("name") for t in e["tags"]]
    if e.get("fields"):
        out["fields"] = {f.get("name"): _field_value(f) for f in e["fields"]}
    if e.get("children"):
        out["contains"] = [ch.get("name") for ch in e["children"]]
    return out


def _compact_tree(nodes: list[dict]) -> list[dict]:
    out = []
    for n in nodes:
        item: dict[str, Any] = {"id": n.get("id"), "name": n.get("name")}
        if n.get("children"):
            item["children"] = _compact_tree(n["children"])
        out.append(item)
    return out


@mcp.tool()
def homebox_locations() -> list[dict[str, Any]]:
    """The location tree: every location and what sits inside it, nested.

    Items are left out; use homebox_search to find them.
    """
    return _compact_tree(client.get_client().get("entities/tree", {"withItems": "false"}))


@mcp.tool()
def homebox_tags() -> list[dict[str, Any]]:
    """All tags, as {id, name, description}."""
    tags = client.get_client().get("tags")
    return [{k: t[k] for k in ("id", "name", "description") if t.get(k)} for t in tags]


def main() -> None:
    """Console-script entry point: run the server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
