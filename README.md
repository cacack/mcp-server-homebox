# mcp-server-homebox

A read-only-by-default [MCP](https://modelcontextprotocol.io) server for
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

Two narrow write tools exist, off by default:

| Tool | What it does |
|---|---|
| `homebox_create_item` | Create an item inside a location |
| `homebox_move_item` | Move an item to another location, optionally setting its quantity |

They're registered only when `HOMEBOX_ALLOW_WRITES=1` is set. Without it the
server is read-only: HomeBox API keys have no scopes (a key can do anything
its user can), so the server enforces it itself, and its HTTP client refuses
anything but GET. Nothing ever deletes.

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
