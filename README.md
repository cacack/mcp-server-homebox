# mcp-server-homebox

A read-only [MCP](https://modelcontextprotocol.io) server for
[HomeBox](https://github.com/sysadminsmedia/homebox), the home inventory app.
Ask "where is the ladder?" and get the location path back.

Requires HomeBox 0.26 or later (the unified entities API).

## Tools

| Tool | What it does |
|---|---|
| `homebox_search` | Search items and locations by text; each result has its location path |
| `homebox_get` | One item or location by id, with its full path, details and contents |
| `homebox_locations` | The location tree |
| `homebox_tags` | All tags |

Nothing writes. HomeBox API keys have no scopes (a key can do anything its
user can), so the server enforces read-only itself: its HTTP client can only
send GET.

## Setup

1. In HomeBox, open your profile and create an API key. Give it an expiry.
2. Store the key in your secrets manager, not in a file.
3. Register the server, passing `HOMEBOX_URL` and `HOMEBOX_TOKEN`:

```json
{
  "mcpServers": {
    "homebox": {
      "command": "uvx",
      "args": ["mcp-server-homebox==X.Y.Z"],
      "env": {
        "HOMEBOX_URL": "https://homebox.example.com",
        "HOMEBOX_TOKEN": "<from your secrets manager>"
      }
    }
  }
}
```

Pin a released version rather than running the latest.

## Development

```sh
uv sync
uv run pytest            # unit tests, no network
uv run pytest --run-acceptance   # live checks; needs HOMEBOX_URL and HOMEBOX_TOKEN
uv run ruff check . && uv run ruff format --check .
```

Releases are cut by release-please from conventional commits and published to
PyPI by `release.yml` through trusted publishing.

## License

MIT
