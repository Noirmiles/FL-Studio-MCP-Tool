<div align="center">

<img src="docs/assets/logo.png" alt="FL Tune Support logo: three mixer faders joined by an EQ curve" width="160">

# FL Tune Support

**An FL Studio MCP server. Let Claude and other AI tools mix with you.**

Ask in plain words. The AI reads your mixer, makes the change in FL Studio,<br />
checks that it worked, and can undo it.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/fl-tune-support?style=flat-square&logo=github)](https://github.com/Noirmiles/fl-tune-support)
[![MIT license](https://img.shields.io/github/license/Noirmiles/fl-tune-support?style=flat-square&color=f4c430)](LICENSE)
[![Tests](https://img.shields.io/github/actions/workflow/status/Noirmiles/fl-tune-support/ci.yml?branch=main&style=flat-square&label=tests)](https://github.com/Noirmiles/fl-tune-support/actions/workflows/ci.yml)
[![Works on Windows 11](docs/assets/windows.svg)](#required-software)

<sub>**English** · [Español](docs/readme/README_es.md) · [Português (Brasil)](docs/readme/README_pt-BR.md) · [Français](docs/readme/README_fr.md) · [Deutsch](docs/readme/README_de.md) · [日本語](docs/readme/README_ja.md) · [简体中文](docs/readme/README_zh.md)</sub>

<a href="docs/setup.md"><img alt="Get started" src="https://img.shields.io/badge/Get%20started-ff9d3c?style=for-the-badge" height="40"></a> <a href="https://github.com/Noirmiles/fl-tune-support/archive/refs/heads/main.zip"><img alt="Download ZIP" src="https://img.shields.io/badge/Download%20ZIP-1b2330?style=for-the-badge" height="40"></a>

<img src="docs/assets/hero.png" alt="You ask whether FL Studio is connected and where the EQ bands on track 1 are set. Claude answers that it is connected and lists seven bands from 63 Hz to 6,324 Hz, all at 0 dB. Next to it, the EQ in FL Studio shows the same bands." width="1000" />

<sub>A real answer from Claude Code, next to the EQ it was reading in FL Studio 2026.</sub>

</div>

## What FL Studio MCP does

[MCP](https://modelcontextprotocol.io/docs/getting-started/intro) is the
standard way for AI apps to use other programs. This one connects them to your
FL Studio mixer, with exact values and no mouse clicks.

| You can ask | What happens |
|---|---|
| *"What's on my vocal track?"* | Reads volume, pan, mute, solo, plugins, sends and plugin settings |
| *"Cut 3 dB at 250 Hz"* | Changes the plugin, then reads the value back |
| *"Turn the vocal down a little and mute the pads"* | Changes volume, pan, mute, solo and sends |
| *"Is my mix too bass-heavy?"* | Measures loudness, frequency balance, transients and stereo width |
| *"What do I have that removes clicks?"* | Searches your own plugins by what they do |
| *"Make the vocal clearer and get rid of the clicks"* | Picks from your plugins, adds them to the track and adjusts them |
| *"Do I have anything like Chris Lord-Alge's gear?"* | Matches your plugins to the gear in the mixing notes |
| *"Undo that"* | Puts the old values back, and switches added effects off |
| *"How do people usually EQ an 808?"* | Searches the bundled mixing notes |

It can't write melodies, record or remove plugins.

## Required software

| You need | Where to get it | Notes |
|---|---|---|
| Windows | | Tested on Windows 11 |
| FL Studio | [image-line.com](https://www.image-line.com/fl-studio-download/) | Tested in 2026 and 21.2.3 |
| Python 3.11, 3.12 or 3.13 | [python.org](https://www.python.org/downloads/latest/python3.13/) | Turn on **Add python.exe to PATH** in the installer |
| loopMIDI | [tobias-erichsen.de](https://www.tobias-erichsen.de/software/loopmidi.html) | Free. Links the server to FL Studio |
| An AI app that runs local MCP servers | [Claude Code](https://code.claude.com/docs/en/setup) or [Claude Desktop](https://claude.com/download) | See [which AI apps work](#which-ai-apps-work) |

## Get started

New to this? The **[step-by-step guide](docs/setup.md)** has pictures and
assumes nothing. The short version:

1. **Install** the software above, and open FL Studio once.
2. **Create a port.** In loopMIDI, type `FLTune-Midi` and click **+**. Leave
   loopMIDI running.
3. **Install the server.** [Download this project](https://github.com/Noirmiles/fl-tune-support/archive/refs/heads/main.zip),
   unzip it somewhere permanent, open PowerShell in its `bridge` folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

4. **Set up FL Studio.** Restart it, open **Options > MIDI settings**, select
   the `FLTune-Midi` input, turn on **Enable** and set **Controller type** to
   **FLTune Support**. FL Studio 21 needs
   [one extra step](docs/setup.md#extra-step-for-fl-studio-21).
5. **Connect your AI.** For Claude Code, run this in the same `bridge` folder:

   ```powershell
   claude mcp add --scope user fltune -- "$PWD\.venv\Scripts\fltune-mcp.exe"
   ```

   For Claude Desktop, follow [this step](docs/setup.md#claude-desktop).

Then ask: *"Is FL Studio connected?"*

Something not working? Open **FL Tune Support** from the Start menu. Its lights
show which part needs fixing, and how. The installer adds it for you, and it's also a
[separate download](https://github.com/Noirmiles/fl-tune-support/releases/latest).

<img src="docs/assets/status-window.png" alt="The FL Tune Support window. loopMIDI, the FLTune-Midi port, the FL Studio script, FL Studio and Your plugins have green lights. The AI app light is gray, with a Show me how button." width="420" />

> [!TIP]
> Save your project before letting an AI change it.

## Compatibility

| FL Studio | Works | Limits |
|---|---|---|
| 2026 | Yes | None known |
| 21.2.3 | Yes | Sends can be switched on and off, but their level can't be set |

Other builds with MIDI settings and MIDI scripting should work, but haven't been
tested. macOS and Linux aren't supported.

### Which AI apps work

The app has to support local MCP servers and run on the same PC as FL Studio.

| AI app | Status |
|---|---|
| Claude Code | Tested |
| Claude Desktop and other apps with local MCP servers | Should work, not tested yet |
| ChatGPT and other AI in a browser | Can't connect yet |

## Good to know

- **Hz and dB** work for Fruity Parametric EQ 2. Other plugins use values from 0
  to 1 until someone [calibrates them](CONTRIBUTING.md#calibrate-a-plugin).
- **The AI can't hear your mix.** It only gets measurements, so trust your ears.
- **Undo** covers everything except play and stop, until the server stops. FL
  Studio doesn't let scripts remove plugins, so undo switches an added effect
  off, or mutes an added instrument. Delete it yourself if you don't want it.
- **Adding plugins** opens FL Studio's plugin picker for a few seconds. Leave
  the mouse and keyboard alone until it closes, and don't minimize FL Studio.
- **Recording:** the audio analysis records everything playing on your default
  Windows output for 4 to 16 seconds, measures it on your PC and deletes it.
- **Privacy:** this project only sends mixer settings, plugin names and
  measurements to the AI app you connect.

## Documentation

- [Setup guide](docs/setup.md): step by step, with pictures and troubleshooting
- [Server reference](bridge/README.md): all 17 tools and the settings
- [Changelog](CHANGELOG.md)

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
