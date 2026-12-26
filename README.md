<div align="center">

<img src="docs/assets/logo.png" alt="FL Tune Support logo: three mixer faders joined by an EQ curve" width="160">

# FL Tune Support: FL Studio MCP Tool

**Tell your AI what the track needs. It makes the change in FL Studio.**

An FL Studio MCP server and AI assistant for mixing and beat making. Ask Claude,<br />
ChatGPT or another AI app in plain words: it writes notes, sets up your mixer and<br />
plugins, checks that it worked, and can undo it.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT license](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/Noirmiles/FL-Studio-MCP-Tool/ci.yml?branch=main&style=flat-square&label=tests)](https://github.com/Noirmiles/FL-Studio-MCP-Tool/actions/workflows/ci.yml)
[![Works on Windows 11](docs/assets/windows.svg)](#required-software)
[![Total control mapping](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FNoirmiles%2FFL-Studio-MCP-Tool%2Fmain%2Fdocs%2Fassets%2Fcontrol-map.json&style=flat-square)](docs/control-map.md)

<sub>**English** · [Español](docs/readme/README_es.md) · [Português (Brasil)](docs/readme/README_pt-BR.md) · [Français](docs/readme/README_fr.md) · [Deutsch](docs/readme/README_de.md) · [日本語](docs/readme/README_ja.md) · [简体中文](docs/readme/README_zh.md)</sub>

<a href="docs/setup.md"><img alt="Get started" src="https://img.shields.io/badge/Get%20started-ff9d3c?style=for-the-badge" height="40"></a> <a href="https://github.com/Noirmiles/FL-Studio-MCP-Tool/archive/refs/heads/main.zip"><img alt="Download ZIP" src="https://img.shields.io/badge/Download%20ZIP-1b2330?style=for-the-badge" height="40"></a>

<img src="docs/assets/hero.jpg" alt="You ask an AI app to put an EQ on track 4 and cut 3 dB at 250 Hz. It adds Fruity Parametric EQ 2, sets band 3 and reads it back: 250 Hz, -3.0 dB. Behind the chat, FL Studio's EQ shows the same dip." width="1000" />

<sub>Real edits in FL Studio 2026. The chat is laid out for the picture.</sub>

</div>

## What FL Studio MCP does

[MCP](https://modelcontextprotocol.io/docs/getting-started/intro) is the
standard way for AI apps to use other programs. This tool connects them to FL
Studio, with exact values and no mouse clicks. The AI can read your mixer, find
and add your plugins, change settings, write melodies, chords and drums, measure
the sound and undo its changes.

## Get started

New to this? The **[step-by-step guide](docs/setup.md)** has pictures and
assumes nothing. The short version:

1. **Install** the [required software](#required-software), and open FL Studio once.
2. **Create a port.** In loopMIDI, type `FLTune-Midi` and click **+**. Leave
   loopMIDI running.
3. **Install the tool.** Open PowerShell and run these one at a time:

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. **Set up FL Studio.** Restart it, open **Options > MIDI settings**, select
   the `FLTune-Midi` input, turn on **Enable** and set **Controller type** to
   **FLTune Support**. FL Studio 21 needs
   [one extra step](docs/setup.md#extra-step-for-fl-studio-21).
5. **Connect your AI.** Cursor and VS Code have a button:

   <a href="https://cursor.com/en/install-mcp?name=fltune&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJmbC1zdHVkaW8tbWNwLXRvb2wiXX0%3D"><img alt="Add to Cursor" src="https://img.shields.io/badge/Add%20to%20Cursor-1b2330?style=for-the-badge" height="32"></a> <a href="https://vscode.dev/redirect/mcp/install?name=fltune&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22fl-studio-mcp-tool%22%5D%7D"><img alt="Add to VS Code" src="https://img.shields.io/badge/Add%20to%20VS%20Code-0078d4?style=for-the-badge" height="32"></a>

   For Claude Code, run this:

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

   For [ChatGPT](docs/setup.md#chatgpt-and-codex), [Claude Desktop](docs/setup.md#claude-desktop)
   or [another AI app](docs/setup.md#other-ai-apps), follow its step in the guide.

Then ask: *"Is FL Studio connected?"*

Something not working? Open **FL Tune Support** from the Start menu. Its lights
show which part needs fixing, and how. Setup adds it for you, and it's also a
[separate download](https://github.com/Noirmiles/FL-Studio-MCP-Tool/releases/latest).

<img src="docs/assets/status-window.png" alt="The FL Tune Support window. loopMIDI, the FLTune-Midi port, the FL Studio script, FL Studio and Your plugins have green lights. The AI app light is gray, with a Show me how button." width="420" />

> [!TIP]
> Save your project before letting an AI change it.

## Required software

| You need | Where to get it | Notes |
|---|---|---|
| Windows | | Tested on Windows 11 |
| FL Studio | [image-line.com](https://www.image-line.com/fl-studio-download/) | Tested in 2026 and 21.2.3 |
| uv | In PowerShell: `winget install --id=astral-sh.uv -e` | Free. Installs the tool, and Python if you need it. Open a new PowerShell window afterwards |
| loopMIDI | [tobias-erichsen.de](https://www.tobias-erichsen.de/software/loopmidi.html) | Free. Links the server to FL Studio |
| An AI app, any one of these | **ChatGPT:** [desktop app](https://chatgpt.com/download) or [Codex](https://learn.chatgpt.com/docs/extend/mcp)<br>**Claude:** [desktop app](https://claude.com/download) or [Claude Code](https://code.claude.com/docs/en/setup)<br>**Other LLMs:** any app that runs local MCP servers, such as [LM Studio](https://lmstudio.ai/), [Cursor](https://cursor.com/) or [VS Code](https://code.visualstudio.com/) | See [which AI apps work](#which-ai-apps-work) |

## Showcases

Each one starts with a single request. The values come from FL Studio itself,
read back after the change.

### Reverb: add an effect and set it

<img src="docs/assets/show-reverb.jpg" alt="Asked for a subtle reverb on track 2, the AI adds Fruity Reeverb 2 and lowers its wet level from 50% to 20%. The plugin is open in FL Studio." width="800" />

The AI picks from the plugins you own, adds one to the track and adjusts it.
FL Studio's scripting has no command for adding plugins, so this tool goes
through FL's own plugin picker, then checks that the right one loaded.

### Levels: change the mixer

<img src="docs/assets/show-levels.jpg" alt="Asked to turn track 1 down a little and mute track 3, the AI sets the volume from 0.80 to 0.70 and mutes track 3. FL Studio's mixer shows both changes." width="800" />

Volume, pan, mute, solo and sends. Say *"undo that"* to step back.

### EQ: read every setting

<img src="docs/assets/show-read.jpg" alt="Asked where the EQ bands on track 1 are, the AI lists seven bands from 63 Hz to 6,324 Hz. FL Studio's EQ shows the same bands." width="800" />

The AI sees the numbers in your plugins, so it can explain a mix before it
changes anything.

Made something with it? Share it in an
[issue](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues).

## How it works

Your AI app picks a tool, such as `find_plugins` or `set_track`. The server on
your PC passes the request to a small script inside FL Studio, which makes the
change and reads the value back. The AI can't hear your mix. It only gets
measurements, so trust your ears.

## What you can control

| You can ask | What happens |
|---|---|
| *"What's on my vocal track?"* | Reads volume, pan, mute, solo, plugins, sends and plugin settings |
| *"Cut 3 dB at 250 Hz"* | Changes the plugin, then reads the value back |
| *"Turn the vocal down a little and mute the pads"* | Changes volume, pan, mute, solo and sends |
| *"Set the compressor's attack to 10 ms"* | Turns the knob until the plugin shows 10 ms |
| *"Turn Serum's main volume down to -12 dB"* | Changes the settings of instruments too |
| *"Put a kick on every beat and claps on 2 and 4"* | Programs the step sequencer |
| *"Write a sad four-chord progression on the piano"* | Writes the notes into the piano roll, or reads and changes the ones you have |
| *"Call track 5 Lead Vox and make it red"* | Names and colors tracks, channels and patterns |
| *"Set the tempo to 92"* | Changes the tempo, or switches patterns |
| *"Play it and tell me what's too loud"* | Watches every track's level and lists problems |
| *"Is my mix too bass-heavy?"* | Measures loudness, frequency balance, transients and stereo width |
| *"What do I have that removes clicks?"* | Searches your own plugins by what they do |
| *"Make the vocal clearer and get rid of the clicks"* | Picks from your plugins, adds them to the track and adjusts them |
| *"Do I have anything like Chris Lord-Alge's gear?"* | Matches your plugins to the gear in the mixing notes |
| *"Sidechain the chords to the kick so they pump"* | Sets up Fruity Limiter with your threshold, ratio and knee |
| *"What's in my arrangement?"* | Reads the playlist: every clip, where it starts and how long it is |
| *"Add a 4 bar intro that loops the melody"* | Moves the song later and places the clips |
| *"Cut two bars out of that sample and loop them"* | Trims, splits, moves and mutes clips, audio too |
| *"Find a vinyl crackle and put it under the intro"* | Searches your sound folders, and places audio in the playlist |
| *"Load a kick, snare and hi-hat from my samples"* | Adds each one as a channel, on the mixer track you want |
| *"Open the filter over the 8 bar build-up"* | Draws an automation clip for any knob, volume or pan |
| *"Export it as a WAV and MP3, with stems"* | Exports to a new folder, with one file per mixer track if you want |
| *"Take bars 9 to 16 out of the song"* | Removes them and closes the gap |
| *"Loop the drop while I listen"* | Repeats those bars, or jumps to any bar |
| *"Make the hi-hats swing and vary their velocity"* | Sets swing, and each step's velocity, pan and pitch |
| *"Delete the reverb on track 2"* | Removes effects and channels, or clones a channel |
| *"Undo that"* | Puts the old values back, and switches added effects off |
| *"How do people usually EQ an 808?"* | Searches the bundled mixing notes |

It can't record or split a finished song into stems yet.

### Total control mapping

The goal is to control all of FL Studio. The [control map](docs/control-map.md)
lists what works and what's missing, area by area, and the badge at the top of this
page shows how far it is. Every missing control says where to start, so pick one and
[send a pull request](CONTRIBUTING.md).

## Compatibility

| FL Studio | Works | Limits |
|---|---|---|
| 2026 | Yes | None known |
| 21.2.3 | Yes | None known |

Other builds with MIDI settings and MIDI scripting should work, but haven't been
tested. macOS and Linux aren't supported.

### Which AI apps work

The app has to support local MCP servers and run on the same PC as FL Studio.

| AI app | Status |
|---|---|
| Claude Code | Tested |
| ChatGPT desktop app and Codex | Should work, not tested yet |
| Claude Desktop | Should work, not tested yet |
| Other LLMs, in any app that runs local MCP servers | Should work, not tested yet |
| ChatGPT, Claude or other AI in a browser | Can't connect yet |

## Also in the box

- **A status window.** Lights show which part of the setup needs fixing, and
  how. It also lists your plugins by what they do.
- **Mixing notes.** Bundled research on engineers, artists and plugins that the
  AI can search, and match to the plugins you own.
- **Audio analysis.** Loudness, frequency balance, transients and stereo width.

## Questions

**Does it work with every plugin?** It can add and adjust the plugins in FL
Studio's own list. 32 plugins were tested in both FL Studio 21 and 2026, from
Waves, FabFilter, Soundtoys, Valhalla, Plugin Alliance, iZotope, Eventide, IK
Multimedia and Antares. Hz, dB, ms and % work wherever the plugin shows a number.

**What does undo cover?** Everything except play and stop, until the server
stops. Undoing an added plugin only switches it off, or mutes its channel. Ask to
delete it if you don't want it. If you changed something by hand in between,
undoing a playlist edit or a deleted plugin is left to FL Studio's own undo.

**Can it see my playlist while the project is open?** Yes. It reads the clips from
your saved project. If something changed since, it also looks at the playlist on
screen, which can take up to a minute in a big project. It never saves for you.

**Something went wrong. What do I send you?** Open **FL Tune Support** from the
Start menu, click **Copy error report** and paste it into an
[issue](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues/new/choose).

**What happens while it adds a plugin?** FL Studio's plugin picker opens for a
few seconds. Leave the mouse and keyboard alone until it closes, and don't
minimize FL Studio.

**Does it take over my mouse?** No. Most changes go through FL Studio's own
scripting. For adding plugins and writing notes, it sends key presses straight to
FL Studio's window. Setting it up the first time takes a few clicks.

**Does it record me?** Only when you ask for an analysis. It records everything
playing on your default Windows output for 4 to 16 seconds, measures it on your
PC and deletes it.

**What gets sent?** Mixer settings, track and plugin names, and measurements go
to the AI app you connect. This project sends nothing anywhere else.

## Documentation

- [Setup guide](docs/setup.md): step by step, with pictures and troubleshooting
- [Server reference](bridge/README.md): all the tools and the settings
- [Changelog](CHANGELOG.md)

## Community

- **[Issues](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues)**: report a
  bug, ask a question or suggest a feature.

## Contributing

Bug reports, plugin calibrations and better translations are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md). Report security problems as described in
[SECURITY.md](SECURITY.md).

## Disclaimer

Not affiliated with or endorsed by Image-Line, Anthropic, OpenAI or Microsoft.
You use it at your own risk. Read the full [disclaimer](DISCLAIMER.md).

## License

[MIT](LICENSE). The undo layer is modelled on
[flstudio-mcp](https://github.com/rosasynthesiz/flstudio-mcp), also MIT.
