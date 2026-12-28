# Control map

What FL Studio can do, and how much of it this server controls. The goal is 100%.

<!-- totals: written by tools/control_map.py -->
**80%** of 110 controls: 84 work, 8 work partly, 18 are missing.

| Area | Mapped |
|---|---|
| [Playing and recording](#playing-and-recording) | 94% |
| [Project](#project) | 77% |
| [Mixer tracks](#mixer-tracks) | 78% |
| [Effects](#effects) | 83% |
| [Channels and instruments](#channels-and-instruments) | 76% |
| [Step sequencer](#step-sequencer) | 100% |
| [Piano roll](#piano-roll) | 100% |
| [Patterns](#patterns) | 71% |
| [Playlist](#playlist) | 96% |
| [Audio clips](#audio-clips) | 0% |
| [Automation](#automation) | 75% |
| [Listening](#listening) | 100% |
<!-- /totals -->

Each row is one thing a person does in FL Studio. **yes** counts 1, **partly** counts
half. A row is only **yes** once it was tested in FL Studio 2026 and 21. Rows were
chosen by us, so the number shows progress on this list, and goes down when someone
adds a control we forgot.

## Help fill it in

Pick a row marked **no**. The last column says where to start: a function in FL
Studio's MIDI scripting, or the menu that has it. Functions marked 2026 are missing in
FL Studio 21. `fl_api_call` lets you try one before writing a tool. Then:

1. Add the tool, with tests. [Contributing](../CONTRIBUTING.md) explains the setup.
2. Change the row to **partly** or **yes**, with the tool's name.
3. Run `python tools\control_map.py` in `bridge`, and say in the pull request which FL
   Studio versions you tested.

## Playing and recording

| Control | Works | Tool, or where to start |
|---|---|---|
| Play and stop | yes | `transport` |
| Read the position and whether it plays | yes | `get_mixer` |
| Jump to a bar | yes | `transport` |
| Switch between pattern and song mode | yes | `transport` |
| Loop a stretch of the song | yes | `loop_bars` |
| Record notes or automation | yes | `record` |
| Record audio from a microphone | yes | `record`, once the user has picked the track's input |
| Change the playback speed | yes | `set_playback` |
| Metronome, count-in and wait for input | partly | `set_playback`. Wait for input: `transport.globalTransport` |

## Project

| Control | Works | Tool, or where to start |
|---|---|---|
| Tempo | yes | `set_tempo` |
| Time signature | partly | `set_time_signature`, in 2026. FL Studio 21 has no function for it |
| Undo our own changes | yes | `undo_last`, `recent_changes` |
| Step through FL Studio's undo history | yes | `fl_history` |
| Read the title, author and genre | partly | `get_project`, in 2026. FL Studio 21 gives only the file's name |
| Export to WAV, MP3, OGG, FLAC or M4A | yes | `export_song`, `export_status`, and `export_project` for a closed project |
| Export stems, one file per mixer track | yes | `export_song` |
| Export MIDI | yes | `export_midi`, one pattern at a time |
| Save a new version | no | `transport.globalTransport`. Only if the user asks |

## Mixer tracks

| Control | Works | Tool, or where to start |
|---|---|---|
| Volume | yes | `set_track`, `set_tracks`, read with `get_mixer` and `get_track` |
| Pan | yes | `set_track` |
| Mute and solo | yes | `set_track` |
| Name and color | yes | `rename` |
| Send to other tracks, with a level | yes | `set_send` |
| Sidechain | partly | `sidechain`, with Fruity Limiter. Other compressors are missing |
| Read levels while it plays | yes | `watch_levels` |
| Stereo separation | yes | `set_track`, read with `get_track` |
| Swap left and right, flip polarity | yes | `set_track` |
| The track's own three-band EQ | yes | `set_track_eq`, read with `get_track` |
| Arm for recording | yes | `set_track` |
| Audio input and output | no | The track's input and output menus |
| Delay compensation | no | The track's latency menu |
| Move, insert or group tracks | partly | `group_tracks`. Moving and inserting: the mixer's menu |

## Effects

| Control | Works | Tool, or where to start |
|---|---|---|
| Find installed plugins by what they do | yes | `find_plugins`, `engineer_gear` |
| Add an effect | yes | `add_effect` |
| Remove an effect | yes | `remove_effect` |
| Switch an effect on or off | yes | `set_effect_enabled` |
| Read and change any parameter | yes | `get_plugin_params`, `set_plugin_params` |
| Set a menu or switch by its name | yes | `set_plugin_params`, `list_choices` |
| Set a parameter in Hz, dB, ms or % | yes | `set_plugin_params`, or `shape_sound` in one word |
| Dry/wet mix of a slot | yes | `set_effect_mix` |
| Turn all of a track's effects off | yes | `set_track` |
| Choose a preset | yes | `choose_preset`, `list_presets`, for presets FL Studio knows. `find_presets` and `add_preset` for files |
| Move or copy an effect to another slot | no | The slot's menu |
| Save and load whole effect chains | no | The mixer's menu |

## Channels and instruments

| Control | Works | Tool, or where to start |
|---|---|---|
| Add an instrument | yes | `add_instrument` |
| Delete and clone a channel | yes | `remove_channel`, `clone_channel` |
| Volume and pan | yes | `set_channel`, read with `get_channels` |
| Mute and solo | yes | `set_channel` |
| Choose its mixer track | yes | `set_channel` |
| Name and color | yes | `rename` |
| Read and change instrument settings | yes | `get_plugin_params`, `set_plugin_params` |
| Pitch | yes | `set_channel` |
| Load a sample or drum kit | yes | `find_samples`, `add_sample` |
| Sampler settings: envelope, filter, stretch, reverse | no | The channel's window |
| Play a single note to hear it | yes | `play_note` |
| Move and group channels | no | The channel rack's menu |
| Layer channels | no | The channel rack's menu |

## Step sequencer

| Control | Works | Tool, or where to start |
|---|---|---|
| Read and program steps | yes | `get_steps`, `set_steps` |
| Velocity, pan and pitch of each step | yes | `set_step_details` |
| Fill every 2, 4 or 8 steps | yes | `set_steps` |
| Swing | yes | `set_swing` |
| Loop one channel's steps | yes | `edit_pattern` |

## Piano roll

| Control | Works | Tool, or where to start |
|---|---|---|
| Read notes | yes | `get_notes` |
| Write melodies and chords | yes | `write_notes`, `compose` |
| Transpose, quantize and humanize | yes | `edit_notes` |
| Velocity and slides | yes | `write_notes`, `edit_notes` |
| Delete chosen notes | yes | `edit_notes` |
| Pan, release, filter and fine pitch of a note | yes | `write_notes`, read with `get_notes` |
| Glue, chop and strum | yes | `edit_notes` |
| Import a MIDI file | yes | `import_midi` |
| Turn audio into notes | yes | `audio_to_notes` |

## Patterns

| Control | Works | Tool, or where to start |
|---|---|---|
| List and select | yes | `get_patterns`, `select_pattern` |
| Name and color | yes | `rename` |
| Start a new pattern | yes | `select_pattern` with an unused number |
| Clone a pattern | yes | `clone_pattern` |
| Set its length | partly | `edit_pattern`, in 2026 |
| Clear, delete and reorder | partly | `edit_pattern` clears, in 2026. The rest: `patterns.movePattern` (2026) |
| Split by channel | no | The pattern menu |

## Playlist

| Control | Works | Tool, or where to start |
|---|---|---|
| Read every clip | yes | `get_playlist` |
| Place pattern clips | yes | `edit_playlist` |
| Copy and loop clips | yes | `edit_playlist` |
| Remove clips | yes | `edit_playlist` |
| Move clips | yes | `edit_clips` |
| Make room for new bars | yes | `insert_bars` |
| Remove bars from the song | yes | `remove_bars` |
| Trim a clip's start or end | yes | `edit_clips` |
| Slice a clip | yes | `edit_clips` |
| Mute a clip | yes | `edit_clips` |
| Place an audio file | yes | `place_audio` |
| Time markers: read, add and jump | yes | `get_markers`, `add_marker`, `transport` |
| Mute and solo a playlist track | yes | `set_playlist_track` |
| Name and color a playlist track | yes | `rename` |
| Several arrangements | partly | `get_playlist` reads the open one |

## Audio clips

| Control | Works | Tool, or where to start |
|---|---|---|
| Split into stems | no | **Extract stems from sample** in the clip's menu. FL Studio downloads the tool for it first |
| Remove reverb | no | **Deverb** in the clip's menu (2026) |
| Volume, fades and crossfades | no | The clip's menu and handles |
| Pitch and time stretch | no | The channel's window |
| Fit to the project's tempo | no | The clip's menu |
| Reverse and normalize | no | The channel's window |
| Render a clip or track to audio | no | The clip's menu |
| Edit in Edison | no | `ui.launchAudioEditor` |

## Automation

| Control | Works | Tool, or where to start |
|---|---|---|
| See which clips are automation | yes | `get_playlist` |
| Create an automation clip for a knob | yes | `automate` |
| Read and change its points | yes | `get_automation`, `edit_automation` |
| Link a knob to a controller | no | `device.linkToLastTweaked` |

## Listening

| Control | Works | Tool, or where to start |
|---|---|---|
| Loudness, frequency balance and stereo width | yes | `analyze_audio`, `review_export` |
| Find tracks that are too loud or clip | yes | `watch_levels`, `check_project` |
| Compare with a reference track | yes | `compare_reference` |
| Find where the music covers the vocal | yes | `check_masking` |
| Find the key and tempo of a sample | yes | `find_key_and_tempo` |
