# bx_glue

> Dual-band VCA bus compressor in the British (SSL G/4000) lineage, with built-in transformer and THD saturation.

## What it does
Brainworx bx_glue is a VCA-style buss compressor modeled on classic British 4000-series glue compressors, extended with a 12 dB/oct two-way crossover so the low and high bands can be compressed independently or linked. The Tone section adds Nickel/Iron input-transformer emulation and Classic/Dirty THD saturation, so it covers both clean glue and dirtier, more colored bus character without an extra plugin. With Band Link at 100% it behaves like a single-band VCA glue; below 100% it sidechains the bands separately so bass pumping doesn't duck the top end.

## Typical chain position
Insert on the mix bus, drum bus, or vocal bus — not a send. On a 2-bus, place after corrective EQ and before final limiter/clipper. On a drum bus, run it after the individual kick/snare comps so it's gluing an already-shaped kit. For parallel rap-vocal "smash" use, route the lead vocal bus to an aux, insert bx_glue, and blend underneath with the Mix knob or aux fader. Pre-comp if you want it grabbing transients; post-comp (after a slower 1176/LA-2A style) if you only want cohesion.

## Typical settings ranges
- **Ratio:** 1.5:1, 2:1, 4:1, 10:1. 2:1 for mix bus, 4:1 for drum/vocal bus, 10:1 only for parallel smash.
- **Attack:** ~0.1-30 ms. 10-30 ms preserves transients (snare snap, vocal consonants); 0.1-1 ms for parallel crush.
- **Release:** ~100-1200 ms plus Auto. Auto or 100 ms for mix bus; 100-300 ms for drum bus to breathe with tempo; 600 ms+ for slower R&B.
- **Threshold:** set for 1-3 dB GR on mix bus, 3-6 dB on drum bus, 6-10 dB on parallel vocal bus.
- **Sidechain HPF:** 60-150 Hz to stop kick/808 from pumping the whole mix; 100 Hz is the safe default.
- **Crossover:** typically 150-300 Hz for drum/mix bus dual-band work.
- **Band Link:** 100% = classic broadband glue; 30-60% lets bass move independently of mids/highs.
- **Tone:** Transformer Nickel (cleaner) or Iron (denser low-mids); THD Classic for subtle warmth, Dirty for grit, Off for clean.

## Pro moves
- **Bass-independent glue:** drop Band Link to ~40%, crossover 180 Hz. Mids/highs get cohesion while 808s stay uncompressed and forward.
- **Parallel smash on rap vocals:** 10:1, attack 0.1 ms, release 100 ms, 8-10 dB GR, Iron + Dirty THD, blend 20-30%.
- **Drum bus punch:** 4:1, attack 30 ms, release Auto, 3-4 dB GR, sidechain HPF 100 Hz. Slow attack keeps transients.
- **Tilt the bus tonally:** use Band Tilt instead of an extra EQ — small positive tilt brightens, negative thickens.
- **Mix into it:** insert early at 2:1, ~1.5 dB GR, Auto release, and build the mix through the compressor (Fab Dupont / classic SSL technique).
- **Vocal bus cohesion:** 2:1, attack 10 ms, release 300 ms, 2-3 dB GR, Nickel transformer, Classic THD, Band Link 100%.

## Common mistakes
- Pushing past 4-5 dB GR on the 2-bus — squashes transients and kills loudness perception.
- Leaving sidechain HPF off on bass-heavy hip-hop, so the 808 modulates the whole mix.
- Fast attack (<1 ms) on the drum bus, which eats snare crack and toms.
- Stacking Dirty THD + Iron on top of an already-saturated chain — distortion masquerades as compression.
- Forgetting to A/B with Auto Gain off — perceived "better" is usually just louder.

## Engineer associations
The 4000-series glue lineage bx_glue draws from is the lingua franca of mix bus compression — Michael Brauer, Chris Lord-Alge, Andrew Scheps, and Tony Maserati all built careers on SSL G-style bus comps. Bx_glue itself is newer (2024-2025) so it doesn't have a deep signature-engineer history yet; it's more often discussed by Brainworx's in-house demo engineers and reviewers like Bobby Owsinski and Production Expert's Larry Holcombe.

## Hip-hop / R&B applications
- **808 + kick bus:** Band Link 40%, crossover 150 Hz, 2:1, 2 dB GR top band — glues the low end without ducking kick transients into the 808 tail.
- **Drum bus (trap kit):** 4:1, attack 30 ms, release Auto, sidechain HPF 100 Hz, 3 dB GR, Classic THD, Iron transformer.
- **Rap vocal bus (lead + ad-libs):** 2:1, attack 10 ms, release 300 ms, Nickel + Classic, 2-3 dB GR for cohesion before a tape/limiter.
- **Parallel rap vocal smash:** dedicated aux, 10:1, attack 0.1 ms, release 100 ms, Iron + Dirty, blend 25%.
- **R&B master bus:** 2:1, attack 30 ms, release Auto, 1.5-2 dB GR, sidechain HPF 80 Hz, Nickel only, THD Off — transparent glue under vocals.
- **Vocal bus de-harshness:** dual-band with crossover at 3 kHz, Band Link 50%, slightly more GR on top band to tame sibilant build-up across stacks.

## Sources
- https://www.plugin-alliance.com/en/products/bx_glue.html — official product page, feature list, 12 dB/oct crossover, Tone/Transformer/THD modes.
- https://www.soundonsound.com/news/brainworx-launch-bxglue — Sound on Sound launch coverage with ratio, Auto release, Band Link, sidechain HPF, emphasis details.
- https://bobbyowsinskiblog.com/new-music-gear-monday-brainworx-bx_glue-buss-compressor-plugin/ — Bobby Owsinski overview, Band Link/Band Tilt behavior, positioning vs. SSL.
- https://files.plugin-alliance.com/products/bx_glue/bx_glue_manual.pdf — official manual PDF (binary; referenced for parameter taxonomy).
- https://www.nailthemix.com/andrew-wade-master-bus-compression — reference for classic SSL-style 2:1/4:1, 10-30 ms attack, 100 ms / Auto release bus comp settings adapted to bx_glue.
