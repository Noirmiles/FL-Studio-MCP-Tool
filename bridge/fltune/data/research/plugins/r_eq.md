# Waves Renaissance EQ

> Six-band paragraphic EQ with selectable Vintage/Modern curves and an asymmetric boost/cut response — the "musical" Waves EQ that sits between the surgical Q10 and a true analog model.

## What it does
Six fully parametric bands (frequency, gain, Q) plus dedicated low and high shelf shapes selectable per band. The headline is the Vintage/Modern toggle: Vintage mode emulates the analog tradition where boosts and cuts have asymmetric Q response (the curve gets narrower as gain increases on a boost, wider on a cut, like classic Pultec/Neve behavior). Modern mode uses constant-Q digital math like Q10. Each band can independently switch shape (bell, low shelf, high shelf, low cut, high cut) and the resonant shelves give that gentle "bump before the slope" you hear on Neve-style shelving. Frequency range 16 Hz to 21 kHz, gain +/-18 dB, Q 0.5 to ~100. Light CPU, no harmonic generation, character is "rounder" than Q10 due to the asymmetric Vintage response rather than added saturation.

## Typical chain position
Tone-shaping EQ after corrective work and compression — second EQ in a vocal or instrument chain, where Q10 has already done the HP and notches and you want a musical lift or scoop. Common on drum bus and mix bus for broad shelving moves. Less suited to surgical de-resonance (Q10 is faster to dial) and not a character/saturation box (use PuigTec or a console emulation for that).

## Typical settings ranges
- **Vocal air shelf:** Vintage mode, high shelf +2 to +4 dB at 10-12 kHz, Q 0.7 — the asymmetric curve makes the boost feel rounder than a Q10 shelf.
- **Vocal presence:** Bell, Q 1-1.5, +1.5 to +3 dB at 3-5 kHz, Vintage mode.
- **Vocal mud:** Bell, Q 1.5, -2 to -3 dB at 250-400 Hz (Vintage mode widens the cut, which usually sounds more natural here).
- **Kick body:** Vintage, bell +2 to +3 dB at 60-80 Hz, -3 dB Q 2 at 350 Hz, +2 dB at 4 kHz for beater.
- **Snare:** +2 dB at 200 Hz body, -2 dB at 500 Hz boxy, +3 dB high shelf at 8 kHz for crack.
- **Bass DI:** +1.5 dB shelf at 80 Hz, -2 dB at 300 Hz, +2 dB at 800 Hz-1 kHz for definition.
- **Drum bus:** Vintage, low shelf +1 dB at 80 Hz, high shelf +1.5 dB at 12 kHz, broad bell -1 dB at 400 Hz.
- **Mix bus:** Vintage, gentle shelves only (+0.5 to +1 dB at 60 Hz and 12 kHz), no surgical bands.

## Pro moves
- **Vintage for boosts, Modern for cuts.** Vintage's asymmetric response makes broad boosts sound rounder; for narrow surgical cuts, Modern's constant Q behaves more predictably. Many engineers run Vintage by default and only flip Modern when notching.
- **Resonant low shelf as a fake Pultec.** Vintage low shelf +2 dB at 60 Hz with Q pushed to ~1.5-2 creates a small resonant bump before the shelf — close to the Pultec EQP-1A low-end trick without the cut.
- **Air shelf in Vintage mode.** The narrowing-on-boost behavior pulls the shelf knee in tighter as you push it, so +4 dB at 12 kHz adds top without smearing 6-8 kHz the way a wide constant-Q shelf would.
- **Pair with R-Compressor.** R-EQ post-R-Comp is a stock "Renaissance chain" — gentle bus glue from R-Comp, musical tone from R-EQ, both with matching Vintage character.
- **Drum bus broad-stroke.** Vintage low shelf at 80 Hz +1 dB, high shelf at 12 kHz +1.5 dB, single -1 dB bell at 400 Hz with Q 1 — fast tonal glue in three moves.

## Common mistakes
- **Treating Vintage as "warm saturation."** R-EQ does not add harmonics. The "vintage" character is purely the asymmetric Q response on boost/cut. If you want harmonic warmth, that is a different plugin (PuigTec, Kramer HLS, Decapitator).
- **Using it for surgical notches.** Q10 is the right tool — R-EQ's Vintage curves widen as you cut, which works against narrow de-resonance work.
- **Stacking it with other Vintage-mode EQs.** Two passes of asymmetric Q response on the same source compounds the "round" feel and quickly sounds smeared.
- **Forgetting the shelves are resonant in Vintage mode.** A high shelf at 8 kHz boosted +4 dB will lift 5-6 kHz harder than expected if Q is wide.
- **Ignoring Modern mode entirely.** When you need predictable surgical work in the same plugin instance, Modern behaves like Q10 — useful when CPU or instance count matters.

## Engineer associations
- **Tony Maserati** — Renaissance EQ on vocals and bus tone-shaping inside otherwise Maserati-VX-style chains (Beyonce, Mary J. Blige, John Legend).
- **Dave Pensado** — credited factory presets on Waves Renaissance line; uses R-EQ for broad vocal tone moves before character processors.
- **Mike Senior** — recommends R-EQ in *Mixing Secrets for the Small Studio* as the default "musical" EQ for tone after Q10 has done surgery.
- **Greg Wells** — uses Renaissance-series across pop production templates for fast tone passes (Adele, Dua Lipa, Katy Perry).

## Hip-hop / R&B applications
- **Rap lead vocal tone (post-corrective):** Vintage, +2 dB shelf at 12 kHz for air, +2 dB bell Q 1 at 4 kHz for diction, -2 dB bell Q 1.5 at 300 Hz for chest weight without mud. Sits after Q10 (corrective) and CLA-2A/76.
- **R&B vocal warmth:** Vintage, +1 dB low shelf at 120 Hz (resonant bump for chest), -1.5 dB at 500 Hz (open the throat), +2 dB shelf at 14 kHz Q 0.7 for breath.
- **808 tone shape:** Modern mode for predictability, +1 dB at 60 Hz, -2 dB at 250 Hz (de-mud), +1 dB at 700 Hz-1 kHz for laptop translation.
- **Trap snare/clap:** Vintage, +3 dB shelf at 8 kHz for snap, -2 dB at 500 Hz to clear the body region, +1.5 dB at 200 Hz for low-end weight.
- **BGV stack bus:** Vintage, gentle high shelf +1.5 dB at 12 kHz, low shelf -1 dB at 200 Hz, broad -1 dB bell at 600 Hz — opens stacked harmonies without thinning them.
- **Drum bus glue:** Vintage, low shelf +1 dB at 70 Hz, high shelf +1 dB at 12 kHz, broad bell -1 dB Q 1 at 400 Hz — tonal pass before bus compression.

## Sources
- [Waves — Renaissance Equalizer product page](https://www.waves.com/plugins/renaissance-equalizer) — official spec: 6 paragraphic bands, Vintage/Modern toggle, asymmetric boost/cut response in Vintage mode, resonant shelf shapes.
- [Waves — Renaissance Equalizer User Guide (PDF)](https://assets.wavescdn.com/pdf/plugins/renaissance-equalizer.pdf) — parameter ranges, Vintage vs Modern Q behavior, shelf resonance characteristics.
- [Mike Senior — Mixing Secrets for the Small Studio](https://www.cambridge-mt.com/ms/) — R-EQ as the standard "musical" EQ recommendation post-Q10 surgery in budget chains.
- [Production Expert — Waves Renaissance Series Workflow](https://www.production-expert.com/production-expert-1/waves-renaissance-series) — practical workflow notes on pairing R-EQ with R-Comp and Vintage-mode tone shaping.
