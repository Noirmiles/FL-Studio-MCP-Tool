# FLTune Support — Bridge

Local Python bridge between a PySide6 app and FL Studio. See
`docs/superpowers/specs/2026-06-11-bridge-v0-milestone-a-design.md`
for the design.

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
pytest
```
