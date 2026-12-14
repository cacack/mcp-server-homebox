from __future__ import annotations

import asyncio
import importlib
import json

import httpx
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_server_homebox import client, server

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


def _tool_names() -> set[str]:
    return {t.name for t in asyncio.run(server.mcp.list_tools())}


def test_write_tools_absent_by_default():
    names = _tool_names()
    assert {"homebox_search", "homebox_get", "homebox_locations", "homebox_tags"} <= names
    assert not names & {"homebox_create_item", "homebox_move_item"}


def test_write_tools_registered_when_allowed(monkeypatch):
    monkeypatch.setenv("HOMEBOX_ALLOW_WRITES", "1")
    try:
        assert {"homebox_create_item", "homebox_move_item"} <= _tool_names_after_reload()
    finally:
        monkeypatch.delenv("HOMEBOX_ALLOW_WRITES")
        importlib.reload(server)


def _tool_names_after_reload() -> set[str]:
    importlib.reload(server)
    return _tool_names()


@pytest.fixture
def writable(api, monkeypatch):
    monkeypatch.setattr(client.get_client(), "allow_writes", True)
    return api


def test_create_item_body_and_path(writable):
    writable.routes["entities"] = httpx.Response(201, json={"id": "new1", "name": "Ladder"})
    writable.routes["entities/new1/path"] = httpx.Response(
        200, json=[GARAGE, SHELF, {"id": "new1", "name": "Ladder"}]
    )
    out = server.homebox_create_item(" Ladder ", "loc-shelf", 2, "aluminum", ["t1"])
    post = writable.requests[0]
    assert post.method == "POST"
    assert json.loads(post.content) == {
        "name": "Ladder",
        "parentId": "loc-shelf",
        "quantity": 2,
        "description": "aluminum",
        "tagIds": ["t1"],
    }
    assert out == {"id": "new1", "name": "Ladder", "path": "Garage > Shelf 2 > Ladder"}


def test_move_item_body_and_path(writable):
    writable.routes["entities/item-ladder"] = httpx.Response(200, json=LADDER)
    writable.routes["entities/item-ladder/path"] = httpx.Response(
        200, json=[GARAGE, {"id": "item-ladder", "name": "Ladder"}]
    )
    out = server.homebox_move_item("item-ladder", "loc-garage")
    patch = writable.requests[0]
    assert patch.method == "PATCH"
    assert json.loads(patch.content) == {"id": "item-ladder", "parentId": "loc-garage"}
    assert out == {"id": "item-ladder", "path": "Garage > Ladder"}


@pytest.mark.parametrize("bad", ["../tags", "a/b", ""])
def test_write_tools_reject_bad_ids(writable, bad):
    with pytest.raises(ToolError, match="invalid"):
        server.homebox_create_item("x", bad)
    with pytest.raises(ToolError, match="invalid"):
        server.homebox_move_item(bad, "loc-garage")
    assert writable.requests == []


def test_write_tools_refused_when_writes_off(api):
    with pytest.raises(ToolError, match="writes are off"):
        server.homebox_create_item("Ladder", "loc-shelf")
    assert api.requests == []
