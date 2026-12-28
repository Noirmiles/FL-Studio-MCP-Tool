# Setup guide

This takes you from nothing to an AI that can work your FL Studio mixer. You
don't need to know how to code. **On a Mac, [start here](#on-a-mac) instead.** It works on
Windows with any FL Studio build
that has **MIDI settings** and MIDI scripting, and has been tested in FL Studio
21.2.3 and FL Studio 2026.

1. [Install the software](#1-install-the-software)
2. [Create the MIDI port](#2-create-the-midi-port)
3. [Install the server](#3-install-the-server)
4. [Set up FL Studio](#4-set-up-fl-studio)
5. [Connect your AI app](#5-connect-your-ai-app)
6. [Try it](#6-try-it)

## 1. Install the software

- **[FL Studio](https://www.image-line.com/fl-studio-download/)**. Open it once,
  so it creates its folders, then close it.
- **uv**, a free installer for Python tools. Open **PowerShell** from the Start
  menu, paste this and press Enter. Then close that window and open a new one:

  ```powershell
  winget install --id=astral-sh.uv -e
  ```

  You don't need to install Python; uv gets it if it's missing.
- **[loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)**, which is
  free. It gives FL Studio and the server a cable to talk through.
- **An AI app that can run local MCP servers.** Pick one:
  - ChatGPT: the [desktop app](https://chatgpt.com/download) or
    [Codex](https://learn.chatgpt.com/docs/extend/mcp)
  - Claude: the [desktop app](https://claude.com/download) or
    [Claude Code](https://code.claude.com/docs/en/setup)
  - Another LLM: any app with local MCP servers, such as
    [LM Studio](https://lmstudio.ai/), [Cursor](https://cursor.com/) or
    [VS Code](https://code.visualstudio.com/)

## 2. Create the MIDI port

Open loopMIDI, then:

1. Type `FLTune-Midi` as the new port name.
2. Click **+**. The port appears in the list.

<img src="assets/setup-loopmidi.png" alt="The loopMIDI window: 1, the New port-name box. 2, the plus button. FLTune-Midi is in the list of ports." width="494" />

Leave loopMIDI running. It has to be running before you start FL Studio. You
only need the `FLTune-Midi` port; the `FLTune-Reply` port in these pictures is
left over from an older version.

## 3. Install the server

In PowerShell, run this. It takes a minute or two and downloads about 120 MB:

```powershell
uv tool install fl-studio-mcp-tool
```

Then this:

```powershell
uvx fl-studio-mcp-tool setup
```

It copies `device_fltune.py` into
`Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support\` (or the same place
in your own FL Studio folder, if you moved it) and adds
**FL Tune Support** to your Start menu.

**FL Tune Support** shows a light for each part of the setup. Open it now and
leave it open while you do the next steps. Once everything works, **Setup** folds away.
Click it to look inside.

<img src="assets/status-window-setup.png" alt="The FL Tune Support window says 1 thing to fix. Setup is open and lists its five parts. loopMIDI has a red light and an Open button." width="420" />

- **Green:** ready.
- **Red:** needs fixing. Where there's a button, it fixes the problem or opens
  the right part of this guide.
- **Gray:** waiting for another step, or not needed.

**Your plugins** counts the plugins FL Studio knows about. Click it to
see them sorted by what they do. If one is missing, open **Options > Manage
plugins** in FL Studio and click **Find installed plugins**, then press
**Rescan** in the list.

If your FL Studio keeps its user data in another folder, set the
`FLTUNE_BRIDGE_DIR` environment variable to the full path of
`Settings\Hardware\FLTune Support` inside that folder. Then open a new PowerShell
window and run the setup command again.

## 4. Set up FL Studio

Start FL Studio. If it was already open, close it and start it again. Open
**Options > MIDI settings**, then:

1. In the **Input** list, select `FLTune-Midi`.
2. Turn on **Enable**.
3. Set **Controller type** to **FLTune Support**.

<img src="assets/setup-fl-midi.png" alt="FL Studio's MIDI settings: 1, the FLTune-Midi input. 2, the Enable switch. 3, Controller type set to FLTune Support." width="500" />

The **FL Studio** light in the FL Tune Support window should turn green. If it
doesn't, open **View > Script output** in FL Studio, choose the **FLTune-Midi**
tab and find the line that starts with `[FLTune]`:

| It says | What to do |
|---|---|
| `... bridge ready` | Nothing. FL Studio is ready. |
| `NOT ready: in MIDI settings, give the FLTune-Midi output the same port number ...` | Do the extra step below. |

### Extra step for FL Studio 21

Scripts in some versions, including FL Studio 21, can't use files, so replies
come back over the same MIDI port. Both sides need the same port number:

- **A:** select `FLTune-Midi` in the **Output** list and set its **Port** to an
  unused number, such as `100`.
- **B:** select `FLTune-Midi` in the **Input** list and set its **Port** to the
  same number.

<img src="assets/setup-fl21-ports.png" alt="FL Studio's MIDI settings: A, the Port box for the FLTune-Midi output. B, the Port box for the FLTune-Midi input." width="500" />

<sub>Shown in FL Studio 2026, before a number is set.</sub>

Then close FL Studio normally, so it saves the settings, and start it again.

## 5. Connect your AI app

### Claude Code

In PowerShell, run:

```powershell
claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
```

Then start Claude Code again.

### Cursor and VS Code

Click the button for your app, then confirm in the app. These haven't been tested
with FL Studio yet.

<a href="https://cursor.com/en/install-mcp?name=fltune&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJmbC1zdHVkaW8tbWNwLXRvb2wiXX0%3D"><img alt="Add to Cursor" src="https://img.shields.io/badge/Add%20to%20Cursor-1b2330?style=for-the-badge" height="32"></a> <a href="https://vscode.dev/redirect/mcp/install?name=fltune&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22fl-studio-mcp-tool%22%5D%7D"><img alt="Add to VS Code" src="https://img.shields.io/badge/Add%20to%20VS%20Code-0078d4?style=for-the-badge" height="32"></a>

### Claude Desktop

1. Open **Settings > Developer** and click **Edit Config**. This shows a file
   named `claude_desktop_config.json`; open it in Notepad.
2. Add the server. If the file already has an `mcpServers` section, add the
   `fltune` part inside it.

```json
{
  "mcpServers": {
    "fltune": {
      "command": "uvx",
      "args": ["fl-studio-mcp-tool"]
    }
  }
}
```

3. Save the file, quit Claude Desktop completely and open it again.

[Claude's help page](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
has more about local servers.

### ChatGPT and Codex

If you have the Codex command line, run:

```powershell
codex mcp add fltune -- uvx fl-studio-mcp-tool
```

If you only have the ChatGPT desktop app, open the file
`%USERPROFILE%\.codex\config.toml` in Notepad, creating it if it isn't there, and
add:

```toml
[mcp_servers.fltune]
command = "uvx"
args = ["fl-studio-mcp-tool"]
startup_timeout_sec = 60
```

Then quit the app completely and open it again. The desktop app and Codex
[share this setting](https://learn.chatgpt.com/docs/extend/mcp). This hasn't been
tested with FL Studio yet. ChatGPT in a browser can't reach programs on your PC.

### Other AI apps

Look for "MCP servers" in the app's settings. The command is `uvx` and its only
argument is `fl-studio-mcp-tool`.

## 6. Try it

Open a project, save it, and ask your AI:

- *"Is FL Studio connected?"*
- *"What's on mixer track 1?"*
- *"Turn track 1 down a little, then undo it."*
- *"Which of my plugins can remove clicks?"*

If the first one fails, the answer says what to fix. You can also open **FL Tune
Support** from the Start menu and look for a red light.

## On a Mac

Mac support is new, and nobody has tried it with FL Studio on a Mac yet. Please
[say how it goes](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues), good or bad.

1. Open FL Studio once, then close it.
2. Install uv. Open **Terminal**, paste this and press Return. Then open a new Terminal
   window:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Make the MIDI port. Open **Audio MIDI Setup**, choose **Window > Show MIDI Studio** and
   double-click **IAC Driver**. Tick **Device is online**, click **+** under the ports, and
   name the new one `FLTune-Midi`.
4. Install the server, one line at a time:

   ```bash
   uv tool install --python 3.13 fl-studio-mcp-tool
   ```

   ```bash
   uvx fl-studio-mcp-tool setup
   ```

5. Start FL Studio and open its MIDI settings. Select the `FLTune-Midi` input, turn on
   **Enable** and set **Controller type** to **FLTune Support**. FL Studio 21 needs
   [one extra step](#extra-step-for-fl-studio-21).
6. For notes: open the piano roll, and in its menu choose **Tools > Scripting > FL Tune
   Support** once each time you start FL Studio. The server then uses FL Studio's shortcut
   for running the last script again. macOS asks you to allow your AI app under **System
   Settings > Privacy & Security > Accessibility**.
7. [Connect your AI app](#5-connect-your-ai-app). If the app can't find `uvx`, run
   `which uvx` in Terminal and use the full path it prints.

The [server reference](../bridge/README.md#on-a-mac) lists what doesn't work on a Mac yet.
There is no status window there; ask your AI *"Is FL Studio connected?"* instead.

## Updating from an older version

Close your AI app and **FL Tune Support**, then run these one at a time and restart
FL Studio:

```powershell
uv tool upgrade fl-studio-mcp-tool
```

```powershell
uvx fl-studio-mcp-tool setup
```

If you installed 0.1.4 or older from the ZIP file, follow steps 1, 3 and 5 again. In
Claude Code, first run `claude mcp remove --scope user fltune`. You can then delete
the old folder.

## Troubleshooting

**Something else fails.** Open **FL Tune Support** from the Start menu and click
**Copy error report**. Read it through, then paste it into a
[new issue](https://github.com/Noirmiles/FL-Studio-MCP-Tool/issues/new/choose). Your
AI app can fetch it too: *"Get the FL Studio error report."*

**A plugin can't be added.** Don't minimize FL Studio, and close any message it
is showing. If the plugin asks for a license or shows an error, open it by hand
once in FL Studio first.

**Script output shows no `[FLTune]` line.** Check that the file is at
`Settings\Hardware\FLTune Support\device_fltune.py`, that `FLTune-Midi` is
enabled as an input, and that you restarted FL Studio.

**"FLTune Support" isn't in the Controller type list.** Run
`uvx fl-studio-mcp-tool setup` again and restart FL Studio.

**`uv` or `uvx` isn't recognized.** Open a new PowerShell window. If your AI app
can't find `uvx`, quit it completely and open it again.

**Setup says FL Studio's settings folder wasn't found.** Open FL Studio once, close
it, and run the command again.

**The AI app says the server took too long to start.** Do step 3 first, so nothing
has to be downloaded when the app starts it.

**Requests time out, or each takes about 5 seconds.** Check that loopMIDI is
running and its port name starts with `FLTune-Midi`. To use another name, set
the `FLTUNE_WAKE_PORT` environment variable to it. If you started loopMIDI after
FL Studio, restart FL Studio.

**The audio analysis reports silence or no sound.** It records the default
Windows output. An ASIO driver can bypass that; choose a driver in FL Studio's
audio settings that plays through Windows.

## How it works

FL Studio scripts can't open network connections. The server sends a short MIDI
message to wake the script. Where scripts can use files, the request and reply
are small JSON files in the script's folder. Elsewhere, both travel through the
MIDI port as SysEx messages.

## Uninstall

Remove `fltune` from your AI app, close it, then run:

```powershell
uv tool uninstall fl-studio-mcp-tool
```

This removes the script and the Start menu shortcut:

```powershell
Remove-Item -Recurse "$env:USERPROFILE\Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support"
Remove-Item "$([Environment]::GetFolderPath('Programs'))\FL Tune Support.lnk"
```

Then restart FL Studio.
