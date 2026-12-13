# CLAUDE.md

Read-only MCP server for HomeBox. User docs: `README.md`.

- `src/mcp_server_homebox/client.py`: httpx client, GET only. Never add a
  method that sends anything else; HomeBox keys are unscoped, so this is the
  only read-only guard. `tests/unit/test_client.py` pins it.
- `server.py`: the tools. Ids go through `_check_id` before reaching a path.
  Raise `ToolError` for anything the model should read.
- API shape: HomeBox's OpenAPI at `backend/app/api/static/docs/openapi-3.json`
  in sysadminsmedia/homebox, for the release tag in use (0.26+).
- Checks: `uv run ruff check . && uv run ruff format --check . && uv run pytest`.
- Conventional commits; PR titles are descriptive, not conventional (CI checks).
- Public repo: placeholder hosts only (`homebox.example.com`), no real URLs or tokens.
