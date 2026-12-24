# FL Tune Support

Lets Claude and other AI tools read, adjust and measure your FL Studio mix.

Ask for something like *"cut some 250 Hz on the vocal and turn the reverb send
down a little"*. The AI reads the mixer, makes the change in FL Studio, reads it
back to confirm, and can undo it.

It is an [MCP](https://modelcontextprotocol.io) server: a link that any AI tool
running on your PC can use to control the mixer exactly, without moving the
mouse. An AI that can also control the desktop can click through the few things
FL Studio doesn't let scripts do.

## What the AI can do

| Tool | What it does |
|---|---|
| `fl_status` | Checks the connection and says how to fix it |
| `get_mixer`, `get_track` | Reads tempo, volume, pan, mute, solo, plugins and sends |
| `get_plugin_params` | Reads a plugin's settings |
| `set_plugin_params` | Changes plugin settings, in Hz or dB where the plugin has been calibrated |
| `set_track`, `set_send` | Changes volume, pan, mute, solo and routing |
| `transport` | Plays or stops |
| `analyze_audio` | Measures loudness, frequency balance, transients and stereo width |
| `recent_changes`, `undo_last` | Lists and undoes its changes |
| `search_mix_notes` | Searches the bundled mixing notes |

## Get started

You need Windows, FL Studio, Python 3.11 or newer, and the free loopMIDI.

1. Follow the [setup guide](bridge/fl/INSTALL.md).
2. [Connect Claude or another MCP client](bridge/README.md#use-it-from-claude-mcp-server).

## Tested versions

| FL Studio | Works | Limits |
|---|---|---|
| 2026 | Yes | None known |
| 21.2.3 | Yes | Sends can be switched on and off, but their level can't be set |

Other builds with MIDI settings and MIDI scripting should work, but haven't been
tested.

## Limits

- The AI tool has to support local MCP servers and run on the same PC. Nothing
  here is specific to one AI, but so far it has only been tested with the MCP
  Python SDK's client. Web tools such as ChatGPT in a browser can't connect yet.
- It can't load plugins or record.
- Real units (Hz, dB) work for Fruity Parametric EQ 2. Other plugins use values
  from 0 to 1 until someone [calibrates them](CONTRIBUTING.md#calibrate-a-plugin).
- The AI can't hear your mix. It only gets measurements, so trust your ears.
- Play and stop can't be undone. Undo history ends when the server stops.

Save your project before letting an AI change it.

## Privacy

- `analyze_audio` records **everything playing on your default Windows output**
  for 4 to 16 seconds, not only FL Studio. It measures the recording on your PC
  and then deletes it.
- Mixer settings and measurements go to the AI you connect, and nowhere else.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems as described in
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). The undo layer is modelled on
[flstudio-mcp](https://github.com/rosasynthesiz/flstudio-mcp), also MIT.

Not affiliated with or endorsed by Image-Line, or by any engineer, artist or
plugin maker named here. FL Studio is a trademark of Image-Line.
