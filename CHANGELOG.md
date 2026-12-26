# Changelog

## 0.1.5 (2026-12-25)

- Installs with one command from PyPI, as `fl-studio-mcp-tool`. No ZIP file, and no
  Python to set up first.
- Buttons add it to Cursor and VS Code.
- Installs or updates its FL Studio script by itself when an AI app starts it.

If you have 0.1.4 or older, see
[Updating from an older version](docs/setup.md#updating-from-an-older-version).

## 0.1.4 (2026-12-25)

- Sidechains a track to another one with Fruity Limiter.
- Reads the playlist while the project is open, places, copies and removes clips,
  and makes room for an intro.
- Trims, splits, moves and mutes clips, removes bars, and loops a few bars.
- Sets each mixer track's own EQ and stereo image, an effect's mix, swing, channel
  pitch, and the velocity, pan and pitch of steps.
- Finds and loads samples, and places audio files in the playlist.
- Draws automation clips for plugin knobs, volume and pan, and changes their points.
- Exports to WAV, MP3, OGG, FLAC or M4A, with one file per mixer track if wanted.
- Loads presets, clones patterns, adds markers, plays single notes and jumps to a bar.
- Deletes effects and channels, and clones channels.
- Sets send levels in FL Studio 21.
- Has a [control map](docs/control-map.md) that shows how much of FL Studio it covers.
- Keeps an error log, with a **Copy error report** button in the status window.

After updating, run `install.ps1` again and restart FL Studio.

## 0.1.3 (2026-12-25)

- Reads, writes and changes piano-roll notes: melodies, chords, transpose,
  quantize and humanize.
- Setup steps for ChatGPT, Codex and other AI apps.

After updating, run `install.ps1` again and restart FL Studio.

## 0.1.2 (2026-12-25)

- Turns knobs to a value in Hz, dB, ms or % on any plugin that shows a number.
- Reads and changes instruments, channels and the step sequencer.
- Sets the volume of tracks and channels in dB.
- Sets the tempo, selects patterns, and names and colors tracks, channels and
  patterns.
- Watches every track's level while the song plays and lists problems.
- Fixed: plugins couldn't be added while another window covered FL Studio.
- Fixed: a request could time out if Windows locked its file for a moment.

After updating, run `install.ps1` again and restart FL Studio.

## 0.1.1 (2026-12-25)

- Finds your plugins and sorts them by what they do, with a list and a Rescan
  button in the status window.
- Matches your plugins to the gear engineers use in the mixing notes.
- Adds effects and instruments, and switches effects on and off.
- Undo switches an added effect off, or mutes an added instrument.

After updating, run `install.ps1` again and restart FL Studio.

## 0.1.0 (2026-12-23)

First public version.

- MCP server with tools to read, change, measure and undo.
- Works in FL Studio 2026 and FL Studio 21.
- Hz and dB settings for Fruity Parametric EQ 2.
- Status window with a light for each part of the setup.
- Setup guide with pictures, a disclaimer, and a README in seven languages.
