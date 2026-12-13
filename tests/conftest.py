"""Shared pytest fixtures and acceptance-test gating.

Unit tests never touch the network: ``api`` swaps ``client.get_client`` for a
real :class:`HomeBoxClient` wired to an ``httpx.MockTransport`` that answers from
a route table, and records every request so tests can check method and auth.

Acceptance tests hit a live HomeBox and are skipped unless you opt in with
``--run-acceptance`` and ``HOMEBOX_URL`` / ``HOMEBOX_TOKEN`` are set.
"""

from __future__ import annotations

import os

import httpx
import pytest

from mcp_server_homebox import client


def pytest_addoption(parser):
    parser.addoption(
        "--run-acceptance",
        action="store_true",
        default=False,
        help="run acceptance tests against a live HomeBox",
    )


_REQUIRED_ACCEPTANCE_ENV = ("HOMEBOX_URL", "HOMEBOX_TOKEN")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-acceptance"):
        missing = [v for v in _REQUIRED_ACCEPTANCE_ENV if not os.environ.get(v)]
        reason = f"acceptance env not set: {', '.join(missing)}" if missing else None
    else:
        reason = "acceptance tests need --run-acceptance"
    if reason:
        skip = pytest.mark.skip(reason=reason)
        for item in items:
            if "acceptance" in item.keywords:
                item.add_marker(skip)


class FakeApi:
    """Route table keyed by path (after /api/v1/), plus a log of requests seen."""

    def __init__(self) -> None:
        self.routes: dict[str, httpx.Response] = {}
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path.removeprefix("/api/v1/")
        if path in self.routes:
            return self.routes[path]
        return httpx.Response(404, json={"error": "not found"})


@pytest.fixture
def api(monkeypatch) -> FakeApi:
    fake = FakeApi()
    hb = client.HomeBoxClient(
        "https://homebox.example.test", "hb_test", transport=httpx.MockTransport(fake.handler)
    )
    monkeypatch.setattr(client, "get_client", lambda: hb)
    return fake
