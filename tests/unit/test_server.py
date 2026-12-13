from __future__ import annotations

import httpx
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_server_homebox import server

GARAGE = {"id": "loc-garage", "name": "Garage"}
SHELF = {"id": "loc-shelf", "name": "Shelf 2", "parent": GARAGE}
LADDER = {
    "id": "item-ladder",
    "name": "Ladder",
    "quantity": 1,
    "entityType": {"name": "Item", "isLocation": False},
    "parent": SHELF,
    "tags": [{"id": "t1", "name": "tools"}],
}


def test_search_returns_location_path(api):
    api.routes["entities"] = httpx.Response(200, json={"items": [LADDER], "total": 1})
    out = server.homebox_search("ladder")
    assert out == {
        "total": 1,
        "results": [
            {
                "id": "item-ladder",
                "name": "Ladder",
                "type": "Item",
                "location": "Garage > Shelf 2",
                "quantity": 1,
                "tags": ["tools"],
            }
        ],
    }
    params = api.requests[0].url.params
    assert params["q"] == "ladder" and params["pageSize"] == "20"


def test_search_clamps_limit(api):
    api.routes["entities"] = httpx.Response(200, json={"items": [], "total": 0})
    server.homebox_search("x", limit=500)
    assert api.requests[0].url.params["pageSize"] == str(server.MAX_RESULTS)


def test_search_rejects_empty_query(api):
    with pytest.raises(ToolError):
        server.homebox_search("  ")


def test_get_includes_path_and_fields(api):
    api.routes["entities/item-ladder"] = httpx.Response(
        200,
        json={
            **LADDER,
            "manufacturer": "Werner",
            "notes": "",
            "fields": [
                {"name": "Length", "type": "number", "numberValue": 8},
                {"name": "Lent to", "type": "text", "textValue": "neighbor"},
            ],
        },
    )
    api.routes["entities/item-ladder/path"] = httpx.Response(
        200,
        json=[
            {"id": "loc-garage", "name": "Garage", "type": "location"},
            {"id": "loc-shelf", "name": "Shelf 2", "type": "location"},
            {"id": "item-ladder", "name": "Ladder", "type": "item"},
        ],
    )
    out = server.homebox_get("item-ladder")
    assert out["path"] == "Garage > Shelf 2 > Ladder"
    assert out["manufacturer"] == "Werner"
    assert "notes" not in out
    assert out["fields"] == {"Length": 8, "Lent to": "neighbor"}


@pytest.mark.parametrize("bad", ["", "../users/self", "a/b", "x?y=1"])
def test_get_rejects_bad_ids(api, bad):
    with pytest.raises(ToolError):
        server.homebox_get(bad)
    assert api.requests == []


def test_locations_tree(api):
    api.routes["entities/tree"] = httpx.Response(
        200,
        json=[{"id": "loc-garage", "name": "Garage", "type": "location",
               "children": [{"id": "loc-shelf", "name": "Shelf 2", "type": "location",
                             "children": []}]}],
    )  # fmt: skip
    assert server.homebox_locations() == [
        {"id": "loc-garage", "name": "Garage", "children": [{"id": "loc-shelf", "name": "Shelf 2"}]}
    ]
    assert api.requests[0].url.params["withItems"] == "false"


def test_tags(api):
    api.routes["tags"] = httpx.Response(200, json=[{"id": "t1", "name": "tools", "color": "#f00"}])
    assert server.homebox_tags() == [{"id": "t1", "name": "tools"}]


def test_every_tool_only_sends_get(api):
    api.routes["entities"] = httpx.Response(200, json={"items": [], "total": 0})
    api.routes["entities/tree"] = httpx.Response(200, json=[])
    api.routes["tags"] = httpx.Response(200, json=[])
    api.routes["entities/e1"] = httpx.Response(200, json={"id": "e1", "name": "E"})
    api.routes["entities/e1/path"] = httpx.Response(200, json=[])
    server.homebox_search("x")
    server.homebox_get("e1")
    server.homebox_locations()
    server.homebox_tags()
    assert {r.method for r in api.requests} == {"GET"}
