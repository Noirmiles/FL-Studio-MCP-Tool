# FL Studio MCP Tool

<!-- mcp-name: io.github.Noirmiles/fl-studio-mcp-tool -->

An MCP server that gives AI apps such as Claude and ChatGPT exact control of FL
Studio on Windows: mixer, plugins, piano roll, playlist, samples, automation and
export. It checks each change and can undo it. The app has to run on the same PC as
FL Studio.

## Install

You need [FL Studio](https://www.image-line.com/fl-studio-download/),
[loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) with a port named
`FLTune-Midi`, and [uv](https://docs.astral.sh/uv/).

```powershell
uv tool install fl-studio-mcp-tool
uvx fl-studio-mcp-tool setup
```

`setup` copies a script into FL Studio's settings folder. Switch it on in FL Studio's
MIDI settings, then add the server to your AI app: the command is `uvx`, the argument
is `fl-studio-mcp-tool`. The [setup guide](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/docs/setup.md) shows each step.

If the script is missing or out of date, the server installs it when it starts.

## Status window

`fltune-status`, or **FL Tune Support** in the Start menu, shows a light for each part
of the setup. It never changes your project. **Copy error report** puts the versions,
lights and latest errors on the clipboard.

## Tools

| Tool | What it does |
|---|---|
| `fl_status` | Checks the connection and says how to fix it |
| `get_mixer`, `get_track` | Reads tempo, volume, pan, mute, solo, plugins and sends |
| `get_channels`, `set_channel` | Reads and changes the channel rack: volume, pan, mute, solo, pitch and mixer track |
| `get_plugin_params` | Reads the settings of an effect or instrument |
| `set_plugin_params` | Changes them, in Hz, dB, ms or % where the plugin shows a number |
| `set_track`, `set_send` | Changes volume (in dB too), pan, mute, solo, stereo image and routing |
| `set_track_eq` | Sets the small equalizer every mixer track has |
| `get_steps`, `set_steps` | Reads and programs the step sequencer |
| `set_step_details`, `set_swing` | Sets each step's velocity, pan or pitch, and the swing |
| `play_note` | Plays one note so you can hear a channel |
| `get_notes`, `write_notes`, `edit_notes` | Reads, writes and changes piano-roll notes: melodies, chords, transpose, quantize |
| `get_patterns`, `select_pattern`, `clone_pattern` | Lists, selects and copies patterns |
| `set_tempo` | Sets the tempo |
| `rename` | Names and colors a mixer track, channel, pattern or playlist track |
| `watch_levels` | Watches every track's level while the song plays and lists problems |
| `find_plugins` | Searches the user's plugins by name or job, such as "remove clicks" |
| `engineer_gear` | Matches the user's plugins to the gear an engineer uses in the mixing notes |
| `add_effect`, `add_instrument` | Adds a plugin to a mixer track or the channel rack |
| `set_effect_enabled`, `set_effect_mix` | Switches an effect on or off, or sets how much of it is mixed in |
| `choose_preset` | Loads the next preset, or one by name |
| `sidechain` | Makes a track duck when another one plays, with Fruity Limiter |
| `remove_effect`, `remove_channel`, `clone_channel` | Deletes or copies through FL Studio's own menus |
| `get_playlist` | Reads every clip: track, starting bar, length and name |
| `edit_playlist` | Places, copies and removes clips |
| `edit_clips` | Trims, moves, splits and mutes clips, audio clips too |
| `find_samples`, `add_sample` | Searches the sound folders in FL Studio's browser, and loads sounds as channels |
| `place_audio` | Puts an audio file in the playlist |
| `automate` | Makes an automation clip for a plugin's knob, or a track's or channel's volume or pan |
| `get_automation`, `edit_automation` | Reads or replaces the points of an automation clip |
| `export_song`, `export_status` | Exports to WAV, MP3, OGG, FLAC or M4A, with one file per mixer track if wanted |
| `insert_bars`, `remove_bars` | Makes room for new bars, or takes bars out of the song |
| `loop_bars` | Repeats a few bars while the song plays |
| `get_markers`, `add_marker` | Reads and adds time markers |
| `set_playlist_track` | Mutes or solos a playlist track |
| `get_error_report` | Versions and the latest errors, for a bug report |
| `transport` | Plays, stops, jumps to a bar, and switches between song and pattern mode |
| `analyze_audio` | Measures loudness, frequency balance, transients and stereo width |
| `recent_changes`, `undo_last` | Lists and undoes its changes |
| `search_mix_notes` | Searches the bundled mixing notes |

Things to know:

- Every change except play and stop can be undone, until the server stops. Undoing
  an added plugin switches it off or mutes its channel; `remove_effect` and
  `remove_channel` delete it.
- Deletions, clones and playlist edits are taken back with FL Studio's own undo.
  That is refused if you changed something in between, so your work stays.
- `get_playlist` reads the saved project file and never saves it. If the project
  changed since, it moves an invisible pointer over the playlist and reads FL
  Studio's hint bar. Your mouse isn't used, but leave it still over FL Studio.
- Clips that are newer than the saved file have no name until you save.
- FL Studio must not be minimized for menus and playlist edits. A clip edit takes a
  few seconds, because each step is checked on the screen.
- `remove_bars` works in the versions it was tested in, FL Studio 21.2 and 2026.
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
- Sounds can only be loaded from this computer, not from a network folder.
- An automation clip takes 5 to 20 seconds. FL Studio's Tools menu and the clip's
  window open while it is made.
- Exports go to a new folder in FL Studio's `Audio\Rendered` folder and never replace
  a file. FL Studio can't be used meanwhile, and M4A takes much longer than the rest.
- It can't export MIDI, because FL Studio would have to replace the project's
  instruments first.
- It can't record or split a finished song into stems.

## Error log

Errors go to `fltune-support.log` in the `FLTune Support` folder below. It stays on
your PC, holds at most 600 KB, and leaves out your Windows name and the notes you
write. Track, plugin and project names can appear in it.

## Settings (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `FLTUNE_BRIDGE_DIR` | `Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support` | Folder for request and response files |
| `FLTUNE_WAKE_PORT` | `FLTune-Midi` | Start of the loopMIDI port's name; case doesn't matter |

## Tests

See [CONTRIBUTING.md](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/CONTRIBUTING.md).

Independent project, not affiliated with Image-Line. See the
[disclaimer](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/DISCLAIMER.md).
