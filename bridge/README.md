# FL Studio MCP Tool

<!-- mcp-name: io.github.Noirmiles/fl-studio-mcp-tool -->

An MCP server that gives AI apps such as Claude and ChatGPT exact control of FL
Studio: mixer, plugins, piano roll, playlist, samples, automation and export. It runs
on Windows, and on macOS as a [first version](#on-a-mac). It checks each change and can undo it. The app has to run on the same PC as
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

## On a Mac

Mac support is new. It is tested on real Macs, but not yet with FL Studio on one, so
please [say how it goes](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues). The
[setup guide](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/docs/setup.md#on-a-mac)
has the steps; the Mac's own IAC Driver replaces loopMIDI.

These need Windows so far, and say so: adding and removing plugins and channels,
`sidechain`, the playlist and automation tools, `add_sample`, exporting, `record`,
`look_at_fl`, `analyze_audio` without a file, and the status window.

## Tools

AI apps send the whole list of tools to the AI with every message. To keep that small, only
the everyday ones are listed, about 6,500 tokens instead of 19,000. The AI sees the names of
the others in `more_tools`, and gets their details when it needs one.

| Tool | What it does |
|---|---|
| `fl_status` | Checks the connection and says how to fix it |
| `get_project` | The project at a glance: name, tempo, length and what's in it |
| `check_project` | Finds common mix problems without playing: unrouted channels, unused effects, forgotten solos, equalizers that boost the same place |
| `get_mixer`, `get_track` | Reads tempo, volume, pan, mute, solo, plugins and sends |
| `get_channels`, `set_channel` | Reads and changes the channel rack: volume, pan, mute, solo, pitch and mixer track |
| `get_plugin_params` | Reads the settings of an effect or instrument |
| `set_plugin_params` | Changes them, in Hz, dB, ms or % where the plugin shows a number, or by name for a menu, such as "High shelf" |
| `list_choices` | Lists what a plugin's menu or switch can be set to |
| `set_track`, `set_send` | Changes volume (in dB too), pan, mute, solo, stereo image, recording and routing |
| `set_tracks`, `group_tracks` | Changes several tracks at once, plays only some, or sends them through one group |
| `set_track_eq` | Sets the small equalizer every mixer track has |
| `get_steps`, `set_steps` | Reads and programs the step sequencer |
| `set_step_details`, `set_swing` | Sets each step's velocity, pan or pitch, and the swing |
| `play_note` | Plays one note so you can hear a channel |
| `get_notes`, `write_notes`, `edit_notes` | Reads, writes and changes piano-roll notes: transpose, quantize, delete, repeat, strum, chop, glue |
| `compose` | Writes chords, a melody, a bassline or drums in a key and style, ragas and maqamat too |
| `get_patterns`, `select_pattern`, `clone_pattern` | Lists, selects and copies patterns |
| `edit_pattern` | Loops one channel's steps, and in FL Studio 2026 sets a pattern's length or empties it |
| `set_tempo` | Sets the tempo |
| `rename` | Names and colors a mixer track, channel, pattern or playlist track |
| `watch_levels` | Watches every track's level while the song plays, lists problems, and plans volumes for the headroom you want |
| `find_plugins` | Gives the user's best plugins for a job, such as "remove clicks", and searches all of them |
| `engineer_gear` | Matches the user's plugins to the gear an engineer uses in the mixing notes |
| `add_effect`, `add_instrument` | Adds a plugin to a mixer track or the channel rack |
| `set_effect_enabled`, `set_effect_mix` | Switches an effect on or off, or sets how much of it is mixed in |
| `choose_preset`, `list_presets` | Loads the next preset or one by name, and lists them |
| `find_presets`, `add_preset` | Searches preset files, and adds a plugin already set up from one |
| `shape_sound` | Makes any plugin brighter, warmer, wider, punchier and so on, by turning the knobs whose names fit |
| `sidechain` | Makes a track duck when another one plays, with Fruity Limiter |
| `remove_effect`, `remove_channel`, `clone_channel` | Deletes or copies through FL Studio's own menus |
| `get_playlist` | Reads every clip: track, starting bar, length and name |
| `edit_playlist` | Places, copies and removes clips |
| `edit_clips` | Trims, moves, splits and mutes clips, audio clips too |
| `find_samples`, `add_sample` | Searches the sound folders in FL Studio's browser, and loads sounds as channels |
| `chop_sample` | Loads a song into Serato Sample and puts its beats on the 32 pads |
| `flip_sample` | Turns the chopped sample into several loops to choose from, each in its own pattern |
| `place_audio` | Puts an audio file in the playlist |
| `automate` | Makes an automation clip for a plugin's knob, or a track's or channel's volume or pan |
| `get_automation`, `edit_automation` | Reads or replaces the points of an automation clip |
| `export_song`, `export_status` | Exports to WAV, MP3, OGG, FLAC or M4A, with one file per mixer track if wanted |
| `export_project` | Exports a saved project file to WAV while FL Studio is closed |
| `review_export` | Measures a finished file part by part, against the loudness streaming services want |
| `insert_bars`, `remove_bars` | Makes room for new bars, or takes bars out of the song |
| `loop_bars` | Repeats a few bars while the song plays |
| `get_markers`, `add_marker` | Reads and adds time markers |
| `set_playlist_track` | Mutes or solos a playlist track |
| `get_error_report` | Versions and the latest errors, for a bug report |
| `transport` | Plays, stops, jumps to a bar or marker, and switches between song and pattern mode |
| `set_playback` | Sets the playback speed, the metronome and the count-in |
| `set_time_signature` | Sets the project's time signature |
| `record` | Records notes, knob movements or a microphone |
| `compare_reference` | Compares the mix with a finished song: loudness, balance, width, dynamics |
| `check_masking` | Finds the frequencies where the music covers the vocal |
| `find_key_and_tempo` | Estimates the key and tempo of a sample |
| `audio_to_notes` | Turns a melody, bassline, chords or drum loop into notes or steps |
| `export_midi`, `import_midi` | Writes a pattern's notes to a MIDI file, or reads one |
| `analyze_audio` | Measures loudness, frequency balance, transients and stereo width |
| `recent_changes`, `undo_last` | Lists and undoes its changes |
| `fl_history` | Steps back or forward in FL Studio's own undo history |
| `search_mix_notes` | Searches the bundled mixing notes, and [your own](#your-own-notes) |
| `import_research` | Adds a folder of your own research to that search, and writes new research in a [set format](../docs/research-template.md) |
| `run_plan` | Runs up to 40 steps in one go, after checking all of them |
| `allow_changes` | Switches changes off, for advice only |
| `more_tools`, `run_reading_tool`, `run_tool` | Find and run the tools that aren't in the AI's list |
| `look_at_fl`, `show_in_fl` | Gives the AI a picture of FL Studio's windows, or opens the right one for you |
| `fl_api_read`, `fl_api_call` | Uses any function of FL Studio's MIDI scripting that has no tool of its own |

Apps that show MCP resources also get `fl://status`, `fl://project`, `fl://mixer`,
`fl://channels`, `fl://patterns` and `fl://markers`.

Things to know:

- Every change except play, stop and `set_playback` can be undone, until the server stops. Undoing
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
- `record` needs the track's input to be chosen in FL Studio's mixer. Recordings stay in
  FL Studio's `Audio\Recorded` folder, also after an undo.
- `audio_to_notes` and `find_key_and_tempo` are estimates. Melodies need one instrument
  or voice alone. The key can come out as its relative major or minor.
- `set_time_signature` needs FL Studio 2026.
- `export_midi` saves the selected pattern, not the whole song.
- Undo is refused once another project was opened.
- It can't split a finished song into stems.
- `fl_api_call` can't save the project. FL Studio can't undo everything it does; the answer
  says so.
- `shape_sound` goes by the knobs' names, so listen to the result.

## Your own notes

Make a folder named `FL Tune Support notes` in your Documents and put `.md` or `.txt`
files in it: artists you like, favorite chains, ideas. `search_mix_notes` searches them
too, and new or changed files count right away. A heading that starts with `##` begins a
new section, and the AI gets one section at a time.

Research that already lives in a folder, such as an Obsidian vault or a Notion export, can
stay where it is: in the status window, click **Your research**,
then **Import a folder...**. Or tell
your AI *"import my research from ..."*. It reads `.md`, `.txt`, `.csv`, `.html` and `.docx`
files. PDFs and databases have to be saved as one of those first.

For the best results, use the [research template](../docs/research-template.md). Its
**Go-to plugins** lines go first when `find_plugins` picks a plugin for a job, and its
**Avoid** lines keep one out. `import_research` gives an AI the template, checks a note
against it and saves it.

They stay on your PC, and this project never uploads them. The sections a search finds
go to the AI app you use.

## Error log

Errors go to `fltune-support.log` in the `FLTune Support` folder below. It stays on
your PC, holds at most 600 KB, and leaves out your Windows name and the notes you
write. Track, plugin and project names can appear in it.

## Settings (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `FLTUNE_BRIDGE_DIR` | `Settings\Hardware\FLTune Support` in FL Studio's user data folder, which is found automatically | Folder for request and response files |
| `FLTUNE_NOTES_DIR` | `FL Tune Support notes` in Documents | Folder with your own notes |
| `FLTUNE_ALL_TOOLS` | off | Set to `1` to put every tool in the AI's list |
| `FLTUNE_READ_ONLY` | off | Set to `1` and the AI can look, but never change anything |
| `FLTUNE_WAKE_PORT` | `FLTune-Midi` | Start of the MIDI port's name; case doesn't matter |

## Tests

See [CONTRIBUTING.md](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/CONTRIBUTING.md).

Independent project, not affiliated with Image-Line. See the
[disclaimer](https://github.com/Noirmiles/FL-Studio-MCP-Tool/blob/main/DISCLAIMER.md).
