"""HomeBox API client, read-only unless writes are switched on.

A thin wrapper over httpx: ``HOMEBOX_URL`` and ``HOMEBOX_TOKEN`` from the
environment, Bearer auth, JSON out. HomeBox API keys carry no scopes (a key can
do anything its user can), so read-only is enforced here: ``post`` and
``patch`` refuse unless the client was built with ``allow_writes=True``, which
``get_client`` sets only when ``HOMEBOX_ALLOW_WRITES=1``.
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
        self,
        base_url: str,
        token: str,
        transport: httpx.BaseTransport | None = None,
        allow_writes: bool = False,
    ) -> None:
        self.allow_writes = allow_writes
        self._http = httpx.Client(
            base_url=base_url.rstrip("/") + "/api/v1/",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30.0,
            transport=transport,
        )

    def get(self, path: str, params: dict | None = None) -> Any:
        return self._send("GET", path, params=params)

    def post(self, path: str, body: dict) -> Any:
        return self._send("POST", path, json=body)

    def patch(self, path: str, body: dict) -> Any:
        return self._send("PATCH", path, json=body)

    def _send(self, method: str, path: str, **kwargs: Any) -> Any:
        if method != "GET" and not self.allow_writes:
            raise HomeBoxError(
                f"{method} {path} refused: writes are off (set HOMEBOX_ALLOW_WRITES=1)"
            )
        try:
            resp = self._http.request(method, path, **kwargs)
        except httpx.HTTPError as e:
            raise HomeBoxError(f"{method} {path} failed: {type(e).__name__}: {e}") from e
        if resp.status_code == 401:
            raise HomeBoxError("HomeBox rejected the token (HTTP 401): check HOMEBOX_TOKEN", 401)
        if resp.is_error:
            raise HomeBoxError(
                f"{method} {path} failed: HTTP {resp.status_code} {resp.text[:200]}",
                resp.status_code,
            )
        try:
            return resp.json()
        except ValueError as e:
            raise HomeBoxError(f"{method} {path} returned non-JSON: {resp.text[:200]}") from e


def writes_enabled() -> bool:
    """True when the environment opts in to writes with HOMEBOX_ALLOW_WRITES=1."""
    return os.environ.get("HOMEBOX_ALLOW_WRITES") == "1"


def get_client() -> HomeBoxClient:
    """Return a cached client built from the environment (creates it on first call)."""
    global _client
    if _client is None:
        url = os.environ.get("HOMEBOX_URL")
        token = os.environ.get("HOMEBOX_TOKEN")
        if not url or not token:
            raise HomeBoxError("HOMEBOX_URL and HOMEBOX_TOKEN must be set")
        _client = HomeBoxClient(url, token, allow_writes=writes_enabled())
    return _client
