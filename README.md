# FLTuneSupport

A toolkit and reference base for AI-assisted hip-hop / R&B mixing in FL Studio.

## What this is

Research plus a working desktop app (`bridge/`) that reads and writes FL Studio mixer and plugin state through a control-surface script and uses a local LLM (Ollama) or OpenAI to suggest and apply mix moves.

## Repo layout

```
research/        — Mix engineering reference docs (techniques, engineers, compression, artists, loudness norms)
docs/            — Project design docs (architecture for FL bridge, etc.)
bridge/          — PySide6 app (bridge/app) + FL Studio control-surface script (bridge/fl); see bridge/README.md and bridge/fl/INSTALL.md
kb/              — (planned) Plugin capability KB + problem → solution mapping (YAML)
recipes/         — (planned) Reusable mix chain prescriptions (JSON)
```

## Status

- [x] Plugin database reorganized (Stereo/Mono/Mono-Stereo/Surround/Universal × All Plugins/Bundles, workflow-numbered)
- [x] Research phase: engineer techniques, compression deep-dive, hip-hop/R&B techniques, artist deep-dives, Billboard loudness norms
- [ ] Plugin capability KB seed
- [x] FL Studio control-surface bridge (file IPC + MIDI wake; param/mixer/routing/transport read & write)
- [x] Desktop app: Plugin, Mixer, Advisor, Master Mixers pages; LLM suggestions with a step runner
- [x] Batched writes + read-back, snapshot/undo safety layer (not yet verified against a live FL Studio)
- [x] Calibrated value curves (Hz/dB/ms instead of normalized 0-1): engine + Fruity Parametric EQ 2; other plugins via `bridge/tools/calibrate.py`
- [ ] Retrieval-based knowledge layer (only the relevant entries per request)
- [ ] MCP server wrapper

## See also

- [Plugin database reorg notes](docs/plugin-db-reorg.md) — what the menu structure looks like now
- [Bridge architecture](docs/bridge-architecture.md) — planned design for the FL Studio API/automation layer
- [research/](research/) — the mix engineering knowledge base
