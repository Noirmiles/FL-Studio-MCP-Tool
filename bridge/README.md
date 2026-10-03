# FLTune Support — Bridge

A PySide6 desktop app that reads and writes FL Studio mixer/plugin state
through a control-surface script (`fl/device_fltune.py`), and uses a
local LLM (Ollama) or OpenAI to suggest mix moves. Requests go over
file IPC woken by a MIDI message (see `fl/INSTALL.md`, "How the bridge
works").

## Setup

```bash
cd bridge
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run the app

```bash
python -m app.main
```

## Install the FL Studio control surface

See `fl/INSTALL.md`.

## Run tests

```bash
QT_QPA_PLATFORM=offscreen python -m pytest -q
```

On headless Linux, the Qt tests also need `libegl1` (`apt install libegl1`).
The audio-analysis tests need the extra packages listed in `fl/INSTALL.md`.

## Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `FLTUNE_BRIDGE_DIR` | `Documents\Image-Line\FL Studio\Settings\Hardware\FLTune Support` | Folder for request/response files |
| `FLTUNE_WAKE_PORT` | `FLTune-Midi` | Name prefix of the loopMIDI wake port (case-insensitive) |
| `FLTUNE_DATA_DIR` | `bridge/app/data` | Inventory, metadata and knowledge files |
| `FLTUNE_OLLAMA_NUM_CTX` | sized from the prompt (8k-32k) | Ollama context window; lower it if the model doesn't fit in VRAM |
| `FLTUNE_OLLAMA_KEEP_ALIVE` | `30m` | How long Ollama keeps the model loaded between requests |
