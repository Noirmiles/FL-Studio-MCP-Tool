# FLTuneSupport

A toolkit and reference base for AI-assisted hip-hop / R&B mixing in FL Studio.

## What this is

Working notes, research, and (eventually) tooling for a project that pairs Claude with FL Studio to help with mixing decisions, plugin chains, and automation. Currently in research / planning phase.

## Repo layout

```
research/        — Mix engineering reference docs (techniques, engineers, compression, artists, loudness norms)
docs/            — Project design docs (architecture for FL bridge, etc.)
bridge/          — (planned) FL Studio Python control surface script + Python bridge agent
kb/              — (planned) Plugin capability KB + problem → solution mapping (YAML)
recipes/         — (planned) Reusable mix chain prescriptions (JSON)
```

## Status

- [x] Plugin database reorganized (Stereo/Mono/Mono-Stereo/Surround/Universal × All Plugins/Bundles, workflow-numbered)
- [x] Research phase: engineer techniques, compression deep-dive, hip-hop/R&B techniques, artist deep-dives, Billboard loudness norms
- [ ] Plugin capability KB seed
- [ ] FL Studio control-surface Python bridge (Layer 1: param read/set)
- [ ] Bridge agent (Layer 2: system tray + modal prompts for manual steps)
- [ ] Recipe runner
- [ ] MCP server wrapper

## See also

- [Plugin database reorg notes](docs/plugin-db-reorg.md) — what the menu structure looks like now
- [Bridge architecture](docs/bridge-architecture.md) — planned design for the FL Studio API/automation layer
- [research/](research/) — the mix engineering knowledge base
