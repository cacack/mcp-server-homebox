from __future__ import annotations

import httpx
import pytest

from mcp_server_homebox import client


def test_client_methods_are_get_post_patch_only():
    public = {n for n in dir(client.HomeBoxClient) if not n.startswith("_")}
    assert public == {"get", "post", "patch"}


@pytest.mark.parametrize("method", ["post", "patch"])
def test_writes_refused_by_default(api, method):
    with pytest.raises(client.HomeBoxError, match="writes are off"):
        getattr(client.get_client(), method)("entities", {"name": "x"})
    assert api.requests == []


def test_writes_sent_when_allowed():
    seen = []
    hb = client.HomeBoxClient(
        "https://homebox.example.test",
        "hb_test",
        transport=httpx.MockTransport(lambda r: seen.append(r) or httpx.Response(200, json={})),
        allow_writes=True,
    )
    hb.post("entities", {"name": "x"})
    hb.patch("entities/e1", {"id": "e1"})
    assert [r.method for r in seen] == ["POST", "PATCH"]


@pytest.mark.parametrize(
    ("value", "expected"), [(None, False), ("0", False), ("true", False), ("1", True)]
)
def test_get_client_reads_allow_writes(monkeypatch, value, expected):
    monkeypatch.setattr(client, "_client", None)
    monkeypatch.setenv("HOMEBOX_URL", "https://homebox.example.test")
    monkeypatch.setenv("HOMEBOX_TOKEN", "hb_test")
    if value is None:
        monkeypatch.delenv("HOMEBOX_ALLOW_WRITES", raising=False)
    else:
        monkeypatch.setenv("HOMEBOX_ALLOW_WRITES", value)
    assert client.get_client().allow_writes is expected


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
