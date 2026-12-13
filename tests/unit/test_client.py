from __future__ import annotations

import httpx
import pytest

from mcp_server_homebox import client


def test_client_has_no_write_methods():
    public = {n for n in dir(client.HomeBoxClient) if not n.startswith("_")}
    assert public == {"get"}


def test_get_sends_bearer_and_api_prefix(api):
    api.routes["tags"] = httpx.Response(200, json=[])
    client.get_client().get("tags")
    req = api.requests[0]
    assert req.method == "GET"
    assert req.url.path == "/api/v1/tags"
    assert req.headers["Authorization"] == "Bearer hb_test"


def test_401_names_the_token(api):
    api.routes["tags"] = httpx.Response(401, json={"error": "unauthorized"})
    with pytest.raises(client.HomeBoxError, match="HOMEBOX_TOKEN"):
        client.get_client().get("tags")


def test_http_error_is_tool_error(api):
    with pytest.raises(client.HomeBoxError, match="HTTP 404"):
        client.get_client().get("nope")


def test_missing_env(monkeypatch):
    monkeypatch.setattr(client, "_client", None)
    monkeypatch.delenv("HOMEBOX_URL", raising=False)
    monkeypatch.delenv("HOMEBOX_TOKEN", raising=False)
    with pytest.raises(client.HomeBoxError, match="must be set"):
        client.get_client()
