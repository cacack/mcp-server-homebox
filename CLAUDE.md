# CLAUDE.md

MCP server for HomeBox, read-only unless `HOMEBOX_ALLOW_WRITES=1`. User docs: `README.md`.

- `src/mcp_server_homebox/client.py`: httpx client. `post`/`patch` refuse
  unless `allow_writes`; HomeBox keys are unscoped, so this is the only
  read-only guard. Never add delete or other methods. `tests/unit/test_client.py`
  pins it.
- Write tools (`homebox_create_item`, `homebox_move_item`) are registered only
  when the env flag is set; keep them narrow.
- `server.py`: the tools. Ids go through `_check_id` before reaching a path.
  Raise `ToolError` for anything the model should read.
- API shape: HomeBox's OpenAPI at `backend/app/api/static/docs/openapi-3.json`
  in sysadminsmedia/homebox, for the release tag in use (0.26+).
- Checks: `uv run ruff check . && uv run ruff format --check . && uv run pytest`.
- Conventional commits; PR titles are descriptive, not conventional (CI checks).
- Public repo: placeholder hosts only (`homebox.example.com`), no real URLs or tokens.
