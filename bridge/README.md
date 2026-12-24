# FL Tune Support: the MCP server

`app/mcp_server.py` gives AI tools exact control of the FL Studio mixer through
a control-surface script (`fl/device_fltune.py`). It has no chat of its own: you
use it from Claude or another MCP client.

## Setup

Follow the [setup guide](fl/INSTALL.md) first.

## Use it from Claude (MCP server)

**Claude Code:** run this from the `bridge` folder:

```powershell
claude mcp add --scope user fltune -- "$PWD\.venv\Scripts\fltune-mcp.exe"
```

**Claude Desktop and other MCP clients:** add this to the client's MCP settings,
with your own path to the `bridge` folder:

```json
{
  "mcpServers": {
    "fltune": {
      "command": "C:\\path\\to\\bridge\\.venv\\Scripts\\fltune-mcp.exe"
    }
  }
}
```

The client has to run on the same PC as FL Studio.

Things to know:

- Every change except play and stop can be undone, until the server stops.
- `analyze_audio` records everything playing on your default Windows output for
  4 to 16 seconds, measures it on your computer and deletes the recording. The
  measurements go to the AI client you use.
- It can't record or load plugins.

## Settings (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `FLTUNE_BRIDGE_DIR` | `Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support` | Folder for request and response files |
| `FLTUNE_WAKE_PORT` | `FLTune-Midi` | Start of the loopMIDI port's name; case doesn't matter |

## Tests

See [CONTRIBUTING.md](../CONTRIBUTING.md).
