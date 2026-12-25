# Setup guide

This takes you from nothing to an AI that can work your FL Studio mixer. You
don't need to know how to code. It works on Windows with any FL Studio build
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
- **[Python 3.13](https://www.python.org/downloads/latest/python3.13/)**. Near
  the bottom of that page, download the **Windows installer (64-bit)**. On its
  first screen, turn on **Add python.exe to PATH**. Versions 3.11 and 3.12 also
  work.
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

1. [Download the project](https://github.com/Noirmiles/FL-Studio-MCP-Tool/archive/refs/heads/main.zip)
   and unzip it somewhere permanent, such as your Documents folder. If you move
   it later, you have to install it again.
2. Open the unzipped folder, then the `bridge` folder inside it.
3. Right-click an empty spot in that folder and choose **Open in Terminal**.
4. Paste this and press Enter:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

It takes a few minutes. It copies `device_fltune.py` into
`Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support\` and installs
the Python packages into `bridge\.venv`. It also adds **FL Tune Support** to
your Start menu. Keep the window open for step 5.

**FL Tune Support** shows a light for each part of the setup. Open it now and
leave it open while you do the next steps:

<img src="assets/status-window.png" alt="The FL Tune Support window. loopMIDI, the FLTune-Midi port, the FL Studio script, FL Studio and Your plugins have green lights. The AI app light is gray, with a Show me how button." width="420" />

- **Green:** ready.
- **Red:** needs fixing. Where there's a button, it fixes the problem or opens
  the right part of this guide.
- **Gray:** waiting for another step, or not needed.

**Your plugins** counts the plugins FL Studio knows about. Click **See list** to
see them sorted by what they do. If one is missing, open **Options > Manage
plugins** in FL Studio and click **Find installed plugins**, then press
**Rescan** in the list.

If your FL Studio keeps its user data in another folder, also copy
`bridge\fl\device_fltune.py` to `Settings\Hardware\FLTune Support\` inside that
folder, and set the `FLTUNE_BRIDGE_DIR` environment variable to the full path of
that `FLTune Support` folder.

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

In the PowerShell window from step 3, which is still in the `bridge` folder, run:

```powershell
claude mcp add --scope user fltune -- "$PWD\.venv\Scripts\fltune-mcp.exe"
```

Then start Claude Code again.

### Claude Desktop

1. Open **Settings > Developer** and click **Edit Config**. This shows a file
   named `claude_desktop_config.json`; open it in Notepad.
2. Add the server, using the real path to your `bridge` folder. Type every `\`
   twice. If the file already has an `mcpServers` section, add the `fltune` part
   inside it.

```json
{
  "mcpServers": {
    "fltune": {
      "command": "C:\\path\\to\\bridge\\.venv\\Scripts\\fltune-mcp.exe"
    }
  }
}
```

3. Save the file, quit Claude Desktop completely and open it again.

[Claude's help page](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)
has more about local servers.

### ChatGPT and Codex

If you have the Codex command line, run this in the `bridge` folder:

```powershell
codex mcp add fltune -- "$PWD\.venv\Scripts\fltune-mcp.exe"
```

If you only have the ChatGPT desktop app, open the file
`%USERPROFILE%\.codex\config.toml` in Notepad, creating it if it isn't there.
Add this with the real path to your `bridge` folder, keeping the single quotes:

```toml
[mcp_servers.fltune]
command = 'C:\path\to\bridge\.venv\Scripts\fltune-mcp.exe'
```

Then quit the app completely and open it again. The desktop app and Codex
[share this setting](https://learn.chatgpt.com/docs/extend/mcp). This hasn't been
tested with FL Studio yet. ChatGPT in a browser can't reach programs on your PC.

### Other AI apps

Look for "MCP servers" in the app's settings and use the full path to
`bridge\.venv\Scripts\fltune-mcp.exe` as the command. It takes no arguments.

## 6. Try it

Open a project, save it, and ask your AI:

- *"Is FL Studio connected?"*
- *"What's on mixer track 1?"*
- *"Turn track 1 down a little, then undo it."*
- *"Which of my plugins can remove clicks?"*

If the first one fails, the answer says what to fix. You can also open **FL Tune
Support** from the Start menu and look for a red light.

## Updating from an older version

Download the new version, run `install.ps1` again as in step 3, and restart FL
Studio. If the new version is in a different folder, repeat step 5 too.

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

**"FLTune Support" isn't in the Controller type list.** Run `install.ps1` again
and restart FL Studio.

**`python` isn't recognized.** Run the Python installer again and turn on
**Add python.exe to PATH**, then open a new PowerShell window.

**The installer can't find the Hardware folder.** Open FL Studio once, close it,
and run the command again.

**It stopped working after you moved the folder.** Delete the `.venv` folder
inside `bridge`, then repeat steps 3 and 5.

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

This removes the script and the Start menu shortcut. Then restart FL Studio and
delete the project folder.

```powershell
Remove-Item -Recurse "$env:USERPROFILE\Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support"
Remove-Item "$([Environment]::GetFolderPath('Programs'))\FL Tune Support.lnk"
```
