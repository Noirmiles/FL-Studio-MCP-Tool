# Setup

FLTune Support works on Windows with any FL Studio build that has **MIDI
settings** and MIDI scripting. It has been tested in FL Studio 21.2.3 and
FL Studio 2026. You need Python 3.11 or newer.

## 1. Create the MIDI port

1. Install [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) and open it.
2. Type `FLTune-Midi` as the new port name and click **+**.
3. Leave loopMIDI running. It has to be running before you start FL Studio.

## 2. Install the script and the server

In PowerShell, from the `bridge` folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

This copies `device_fltune.py` into
`Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support\` and installs
the Python packages into `bridge\.venv`.

If your FL Studio keeps its user data in another folder, also copy
`bridge\fl\device_fltune.py` to `Settings\Hardware\FLTune Support\` inside that
folder, and set the `FLTUNE_BRIDGE_DIR` environment variable to the full path of
that `FLTune Support` folder.

## 3. Set up FL Studio

1. Start FL Studio. If it was already open, close it and start it again.
2. Open **Options > MIDI settings**.
3. In the **Input** list, select `FLTune-Midi`, turn on **Enable**, and set
   **Controller type** to **FLTune Support**.
4. Open **View > Script output** and find the line that starts with `[FLTune]`:

| It says | What to do |
|---|---|
| `... bridge ready` | Nothing. Setup is done. |
| `NOT ready: in MIDI settings, give the FLTune-Midi output the same port number ...` | Do the extra step below. |

### Extra step for FL Studio 21

Scripts in some versions, including FL Studio 21, can't use files, so replies
come back over the same MIDI port:

1. In **MIDI settings**, select `FLTune-Midi` in the **Input** list and set its
   **Port** to an unused number, such as `100`.
2. Select `FLTune-Midi` in the **Output** list and set its **Port** to the same
   number.
3. Close FL Studio normally, so it saves the settings, and start it again.

One loopMIDI port is enough; you don't need a second one for replies. FL Studio
21 can switch sends on and off but can't set send levels.

## 4. Check it

Connect your AI tool as described in [the bridge README](../README.md), then ask
it to check the FL Studio connection.

## Troubleshooting

**Script output shows no `[FLTune]` line.** Check that the file is at
`Settings\Hardware\FLTune Support\device_fltune.py`, that `FLTune-Midi` is
enabled as an input, and that you restarted FL Studio.

**"FLTune Support" isn't in the Controller type list.** Run `install.ps1` again
and restart FL Studio.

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

This removes the script. Then restart FL Studio.

```powershell
Remove-Item -Recurse "$env:USERPROFILE\Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support"
```
