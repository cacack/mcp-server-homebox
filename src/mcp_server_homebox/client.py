"""HomeBox API client, read-only.

A thin wrapper over httpx: ``HOMEBOX_URL`` and ``HOMEBOX_TOKEN`` from the
environment, Bearer auth, JSON out. HomeBox API keys carry no scopes (a key can
do anything its user can), so read-only is enforced here: the client has no
method that sends anything but GET.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from mcp.server.mcpserver.exceptions import ToolError

_client: HomeBoxClient | None = None


class HomeBoxError(ToolError):
    """An API call failed; the message is meant to be read by the model.

    A ToolError so mcp passes the message through instead of a generic error.
    ``status`` is the HTTP status code when the API answered with an error.
    """

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class HomeBoxClient:
    def __init__(
        self, base_url: str, token: str, transport: httpx.BaseTransport | None = None
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/") + "/api/v1/",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30.0,
            transport=transport,
        )

    def get(self, path: str, params: dict | None = None) -> Any:
        try:
            resp = self._http.get(path, params=params)
        except httpx.HTTPError as e:
            raise HomeBoxError(f"GET {path} failed: {type(e).__name__}: {e}") from e
        if resp.status_code == 401:
            raise HomeBoxError("HomeBox rejected the token (HTTP 401): check HOMEBOX_TOKEN", 401)
        if resp.is_error:
            raise HomeBoxError(
                f"GET {path} failed: HTTP {resp.status_code} {resp.text[:200]}", resp.status_code
            )
        try:
            return resp.json()
        except ValueError as e:
            raise HomeBoxError(f"GET {path} returned non-JSON: {resp.text[:200]}") from e


def get_client() -> HomeBoxClient:
    """Return a cached client built from the environment (creates it on first call)."""
    global _client
    if _client is None:
        url = os.environ.get("HOMEBOX_URL")
        token = os.environ.get("HOMEBOX_TOKEN")
        if not url or not token:
            raise HomeBoxError("HOMEBOX_URL and HOMEBOX_TOKEN must be set")
        _client = HomeBoxClient(url, token)
    return _client
