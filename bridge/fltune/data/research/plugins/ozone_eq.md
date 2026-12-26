# iZotope Ozone EQ

> 8-band surgical and vibe EQ inside Ozone with Digital/Analog/Vintage/Baxandall shapes, dynamic nodes, Mid/Side, and Match EQ.

## What it does
The Ozone Equalizer is an 8-band parametric mastering EQ that lets you mix filter shapes per band (peak, proportional Q, band shelf, Baxandall, Pultec-style Vintage, resonant shelves, brickwall HP/LP). A global Analog/Digital toggle swaps IIR analog-modeled curves with phase coloration for FIR linear/minimum-phase precision filters. Any band can be flipped to Dynamic for threshold-based ducking/lifting, set to Mid or Side, or driven by Match EQ to chase a reference spectrum. Character is clean by default in Digital mode; Analog mode adds slight phase smear and a touch of harmonic glue around boosts.

## Typical chain position
On the master bus, place Ozone EQ first in the chain for broad tonal shaping before Dynamics/Maximizer, and again last (post-limiter check) for surgical touch-ups under 0.5 dB. On groups (drum bus, vocal bus), insert post-comp for tone, pre-comp for problem subtraction. Use linear phase (Digital, phase = 0%) on parallel/sum busses to avoid comb filtering; minimum phase (Analog or Digital 100%) for transients (drums, kick).

## Typical settings ranges
- Sub shelf: Vintage Low Shelf at 30 Hz or 60 Hz, +1 to +2 dB (Pultec-style boost)
- Pultec trick: same Vintage band, boost 60 Hz +1.5 dB and cut 60 Hz +1 dB simultaneously
- HPF: 24 dB/oct Brickwall at 20-30 Hz to kill subsonic rumble
- Mud cut: bell 200-400 Hz, -0.5 to -1.5 dB, Q 1.0-1.5 (often on Mid channel only)
- Boxy nasal: 500-800 Hz, -0.5 to -1 dB, Q 2.0
- Presence: bell 3-5 kHz, +0.3 to +1 dB, Q 0.7-1.0
- Air shelf: high shelf 12-16 kHz, +0.5 to +1.5 dB (Baxandall for musical curve, Analog mode)
- Master moves: keep all cuts/boosts under ~1 dB; broad Q (0.5-1.0) for tonal, narrow (3-10) only for surgical problems
- Dynamic node threshold: -20 to -30 dB on harshness bands (2-4 kHz), ratio implicit via range setting

## Pro moves
1. **Pultec low-end trick** — Vintage Low Shelf at 60 Hz, dial boost and attenuation together; the asymmetric curves leave a fat sub boost with a tightening dip at ~150-200 Hz. Adds weight without RMS bloat.
2. **Mid/Side mud carve** — switch a single band to Mid, cut 250-350 Hz by 1 dB. Cleans kick/bass center without thinning side guitars/keys.
3. **Side air, Mid tame** — Baxandall high shelf +1.5 dB at 12 kHz on Side only for stereo sparkle; small -0.5 dB Mid cut at 8 kHz to keep vocal de-essed.
4. **Dynamic node for sibilance** — bell at 6-8 kHz, Q 4, set band to Dynamic, threshold so it ducks 1-2 dB only on harsh hits. Functions as broadband de-esser on the master.
5. **Match EQ as reference compass** — capture your mix snapshot, capture a hip-hop reference, then dial the match slider to 30-50 percent and smooth to ~30 percent. Don't paste it raw; use it to identify deltas.
6. **Linear vs minimum phase A/B** — on drum bus boosts, flip phase slider 0 → 100 percent to compare transient smear vs phase rotation. Minimum phase usually wins on kick/snare.

## Common mistakes
- Boosting more than 1-2 dB on the master — magnified across the whole mix, fatigues fast.
- Using linear phase on drum-heavy material — pre-ringing softens transients (kick punch dies).
- Stacking Vintage and Analog on every band for "warmth" — phase smear compounds and stereo image blurs.
- Forgetting Mid/Side context — surgical cuts that read clean on Stereo can hollow out the Side image.
- Trusting Match EQ at 100 percent — it copies room/tonal artifacts of the reference verbatim, including its flaws.

## Engineer associations
Ozone is house-standard at streaming masters and bedroom mastering ops; mix engineers like Luca Pretolesi (Diplo, Major Lazer) and Andrew Scheps have demoed Ozone workflows publicly. Master Assistant's hip-hop/rap target profiles are tuned from chart references — common starting point for engineers like Colin Leonard's SING-influenced loudness targets.

## Hip-hop / R&B applications
- **Trap master**: Brickwall HPF 25 Hz → Vintage Low Shelf +1.5 dB at 60 Hz (Pultec trick with +0.5 dB cut) → Mid bell -1 dB at 300 Hz → Side Baxandall high shelf +1 dB at 14 kHz → Dynamic node at 3.5 kHz threshold -22 dB to tame 808 distortion harmonics.
- **R&B vocal master**: Analog mode, low shelf -0.5 dB at 200 Hz (Mid only) to clear chest boom, bell +0.5 dB at 4 kHz for diction, Baxandall +1 dB at 15 kHz for breath/air.
- **Boom-bap**: Digital mode minimum phase, broad bell +0.7 dB at 80 Hz for kick body, -1 dB at 400 Hz for tape mud emulation, +0.5 dB shelf at 10 kHz for hat sheen.
- **Drum bus (pre-master)**: insert Ozone EQ post-comp, Vintage shelf +2 dB at 100 Hz, dynamic bell -2 dB at 2.5 kHz triggered by snare for harsh cracks.

## Sources
- https://docs.izotope.com/ozone11/en/equalizer/index.html — Ozone 11 EQ manual: filter shapes, modes, Mid/Side, dynamic nodes.
- https://www.izotope.com/en/learn/advanced-eq-mastering-tips — iZotope guide: subtractive bias, sub-1 dB moves, presence/air targets.
- https://www.izotope.com/en/learn/4-uses-for-ozones-vintage-modules.html — Vintage module philosophy, Pultec EQP-1A / MEQ-5 lineage.
- https://www.izotope.com/en/learn/how-to-eq-your-master — Master bus EQ principles, broad bandwidths, shelf usage.
- https://blog.mixanalog.com/pultec-eq-tutorial — Pultec low-end trick mechanics, 60/100 Hz frequency selection.
- https://www.izotope.com/en/learn/10-steps-to-a-quick-master-in-ozone — Master Assistant + EQ workflow, hip-hop target profiles.
