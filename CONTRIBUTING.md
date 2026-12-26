# Contributing

Bug reports should include the error report: open **FL Tune Support** from the Start
menu and click **Copy error report**. If the script itself doesn't start, add the
`[FLTune]` lines from **View > Script output**.

## Add a control

The [control map](docs/control-map.md) lists what the server can't do in FL Studio yet,
with a place to start for each. Pick a row, add the tool, and update the map with it.

## Set up

You need Python 3.11 or newer. Clone the project and run these in its `bridge` folder.
The first one installs the server from your copy:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
```

They don't need FL Studio.

To check a change against a running FL Studio, open a **scratch project**, put
Fruity Parametric EQ 2 on mixer track 1, start playback, and run:

```powershell
.\.venv\Scripts\python.exe tools\live_check.py --track 1 --send-to 2
```

## Sort a plugin

If a plugin is under the wrong job, or under "Not sorted", add a name pattern to
`bridge/fltune/data/plugin_jobs.json`. `*` matches anything, and a pattern that
starts with `!` excludes a name. `gear.json` in the same folder links classic
gear to the plugins that copy it.

## Calibrate a plugin

FL Studio only accepts values from 0 to 1. For Hz or dB, the server turns the
knob until the plugin shows the right number, which takes about a second.
Calibration measures the whole range once, so the value can be set at once.

1. Save your project, stop playback and turn your speakers down. Every knob
   moves through its full range, and is put back afterwards.
2. Load the plugin, note its mixer track, and run this from `bridge`. Slots
   count from 0 here, so the first slot is `0`:

```powershell
.\.venv\Scripts\python.exe tools\calibrate.py --track 3 --slot 0
```

3. Open a pull request with the new file in `bridge/fltune/data/curves/`.
