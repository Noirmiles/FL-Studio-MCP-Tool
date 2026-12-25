# FL Tune Support: the MCP server

`app/mcp_server.py` gives AI tools exact control of the FL Studio mixer through
a control-surface script (`fl/device_fltune.py`). It has no chat of its own: you
use it from ChatGPT, Claude or another MCP client.

## Setup

Follow the [setup guide](../docs/setup.md). It covers ChatGPT, Codex, Claude
Code, Claude Desktop and other MCP clients. The client has to run on the same PC as FL Studio.

## Status window

`.venv\Scripts\fltune-status.exe`, or **FL Tune Support** in the Start menu,
shows a light for each part of the setup. It never changes your project.
`tools\build_status_app.ps1` builds it as one file that needs no Python.

## Tools

| Tool | What it does |
|---|---|
| `fl_status` | Checks the connection and says how to fix it |
| `get_mixer`, `get_track` | Reads tempo, volume, pan, mute, solo, plugins and sends |
| `get_channels`, `set_channel` | Reads and changes the channel rack: volume, pan, mute, solo and mixer track |
| `get_plugin_params` | Reads the settings of an effect or instrument |
| `set_plugin_params` | Changes them, in Hz, dB, ms or % where the plugin shows a number |
| `set_track`, `set_send` | Changes volume (in dB too), pan, mute, solo and routing |
| `get_steps`, `set_steps` | Reads and programs the step sequencer |
| `get_notes`, `write_notes`, `edit_notes` | Reads, writes and changes piano-roll notes: melodies, chords, transpose, quantize |
| `get_patterns`, `select_pattern` | Lists and selects patterns |
| `set_tempo` | Sets the tempo |
| `rename` | Names and colors a track, channel or pattern |
| `watch_levels` | Watches every track's level while the song plays and lists problems |
| `find_plugins` | Searches the user's plugins by name or job, such as "remove clicks" |
| `engineer_gear` | Matches the user's plugins to the gear an engineer uses in the mixing notes |
| `add_effect`, `add_instrument` | Adds a plugin to a mixer track or the channel rack |
| `set_effect_enabled` | Switches an effect on or off |
| `transport` | Plays or stops |
| `analyze_audio` | Measures loudness, frequency balance, transients and stereo width |
| `recent_changes`, `undo_last` | Lists and undoes its changes |
| `search_mix_notes` | Searches the bundled mixing notes |

Things to know:

- Every change except play and stop can be undone, until the server stops. Undoing
  an added plugin switches it off or mutes its channel, because FL Studio scripts
  can't remove plugins.
- Plugins come from FL Studio's own list. New ones show up after **Find installed
  plugins** in FL Studio's Plugin Manager.
- For notes, the server writes a small script named `FL Tune Support` into FL
  Studio's `Piano roll scripts` folder and has FL Studio run it. The piano roll
  opens and its menu shows for a moment. FL Studio's own undo history gets a step
  each time, even for reading.
- `watch_levels` reads FL Studio's meters about 20 times a second or less, so it
  can miss a very short peak.
- To add a plugin, the server briefly puts a copy of its entry in a folder named
  `FL Tune Support (temporary)` in FL Studio's plugin database, picks it in the
  plugin picker, and removes the copy. FL Studio comes to the front while it does.
- `analyze_audio` records everything playing on your default Windows output for
  4 to 16 seconds, measures it on your computer and deletes the recording. The
  measurements go to the AI client you use.
- It can't record or remove plugins.

## Settings (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `FLTUNE_BRIDGE_DIR` | `Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support` | Folder for request and response files |
| `FLTUNE_WAKE_PORT` | `FLTune-Midi` | Start of the loopMIDI port's name; case doesn't matter |

## Tests

See [CONTRIBUTING.md](../CONTRIBUTING.md).
