"""Live checks against a real HomeBox. Opt in with --run-acceptance."""

from __future__ import annotations

import pytest

from mcp_server_homebox import server

pytestmark = pytest.mark.acceptance


def test_locations_and_search():
    tree = server.homebox_locations()
    assert isinstance(tree, list)
    if tree:
        out = server.homebox_search(tree[0]["name"])
        assert out["total"] >= 1
