# Changelog

## 0.2.0 (2026-12-27)

New:

- Runs on macOS, as a first version. It is tested on Macs, but not yet with FL Studio
  there. Adding plugins, the playlist and exporting still need Windows.
- Writes chords, melodies, basslines and drums in any key and 15 drum styles.
- Checks a project for common mix problems, without playing it.
- Sets plugin menus and switches by name, such as "High shelf" on an EQ band.
- Makes a sound brighter, warmer, wider or punchier in one word.
- Searches preset files, and adds plugins already set up.
- Changes, mutes or groups several mixer tracks at once.
- Deletes, repeats, strums, chops and glues notes.
- Sets a pattern's length, empties it, and loops one channel's steps in it.
- Jumps to a time marker by name.
- Exports projects that aren't open, and reviews a finished file part by part.
- Runs a plan of several steps, and has a read-only mode for advice only.
- Shows the AI a picture of FL Studio's windows.
- Lets the AI use every function of FL Studio's MIDI scripting.
- Imports your own research: point it at a folder of notes, in the status window or by
  asking your AI, and it searches them too. They stay on your PC.
- Picks plugins like an engineer would: a short list for each job, starting with what comes
  with FL Studio, then the widely used ones you own, then what your own research says.
- Has a template for research that any AI can fill in, checks notes against it, and saves
  them where the tool finds them.
- Keeps what the AI has to read short: everyday tools are listed, the others are looked up
  when needed.
- Works faster. Setting a plugin in Hz, dB or ms takes about half the time, much less for a
  knob it set before, and automation about a third less.
- A calmer status window. Setup folds away once it works and opens by itself when something
  needs fixing.
- Tries a second time by itself when FL Studio ignores a plugin it was asked to add.
- Searches five more research guides on engineers, compression and hip-hop mixing.
- Records notes, knob movements or a microphone.
- Turns a hummed melody, a bassline, chords or a drum loop into notes.
- Estimates the key and tempo of a sample.
- Compares your mix with a song you like, and finds where the music covers the vocal.
- Plans one volume change for all tracks to get the headroom you want.
- Exports and imports MIDI files.
- Sets the playback speed, metronome and count-in, and the time signature in FL
  Studio 2026.
- Sets each note's pan, release, filter, fine pitch and portamento.
- Undoes several steps at once, and can step through FL Studio's own undo history.
- Loads a song into Serato Sample and puts its beats on the pads, then writes
  several loops out of them for you to choose from.
- Reads FLAC, MP3, OGG and AIFF files, and the WAV files that come with FL Studio.

Fixed:

- FL Studio 21 loses a message now and then, which could stop a request such as adding a
  plugin. It now asks again, and never makes a change twice.
- The first plugin added after FL Studio started sometimes wasn't.
- Track levels were shown too high, by 6 dB at -8 dB and more on quieter tracks. FL
  Studio's meters don't use the scale its documentation gives.
- Undo could put old values into another project opened in the meantime.
- Removing an effect could wrap it in Patcher instead, depending on where the mouse was.
- Making an automation clip failed after an earlier one was undone and an effect was
  then added or removed.
- A control that shows "Off" couldn't be set in Hz, dB or ms.
- Some Waves plugins, such as Curves AQ, stopped at the wrong value because they keep
  showing the old one until a value is sent twice.
- Automating failed, or opened FL Studio's About window, while your mouse rested on the
  playlist and certain plugins were loaded.
- Reading the playlist failed while FL Studio was saving a backup.
- A search for a value could start from an old text the plugin still showed, and end on
  the wrong setting.
- Frequencies written as "1.93k Hz" (Brainworx) are understood.
- Removing a channel could delete the one above it instead, if a big instrument was
  still opening. The menu is now checked before anything is deleted.
- Adding a plugin failed while you were typing, for example in a game: your keys went
  into FL Studio's plugin search.
- Edison, Fruity Convolver and Fruity Love Philter couldn't be removed.
- VFX plugins were taken for the wrong plugin and switched off. FL Studio puts them
  inside Patcher.
- Fruity Scratcher's Mute, which reports its value backwards, wasn't put back by undo.
- Automation couldn't be made while an Edison window was open.
- Automation and playlist edits often failed next to plugins that slow FL Studio down.
- Reading the playlist looks again when FL Studio's hint bar shows something else.
- The playlist couldn't be read while your mouse rested on an automation clip's knob in
  the channel rack.
- One control that turned out to be off stopped the other changes in the same request, and
  wasn't always put back (Serato Sample).
- FL Studio 21: notes couldn't be read or written while your mouse rested over the piano
  roll. Reading them is also about four times faster.
- Times written with "Secs" (UltraTap) were taken for the wrong length.
- A menu choice that a plugin first shows and then drops again (Diva) is now set right.
- Undoing several settings at once could miss one that another setting had moved.
- Controls in the unused modules of Distructor could jump to values such as +120 dB.
  They are set back now, with an explanation.
- FL Studio's folder wasn't found if Documents or FL Studio's user data was moved, for
  example by OneDrive.

Several of these ideas came from other projects. See the
[credits](README.md#credits).

If you used `setup` before, restart FL Studio once after updating.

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
