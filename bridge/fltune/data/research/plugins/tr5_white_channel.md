# IK Multimedia T-RackS White Channel

> SSL 9000-series modeled channel strip — clean, modern, surgical; the 2000s pop/hip-hop sound in one slot.

## What it does
A faithful emulation of the SSL 9000 J / Super-Analogue large-format console channel strip: HPF/LPF filters, a 4-band parametric EQ (LF, LMF, HMF, HF), a feed-forward VCA compressor, and an expander/gate. The "White" character is the antithesis of the British Channel's gritty 4000-series — extended low end, glassy top, distortion-free headroom, and very low noise. The EQ offers two circuit modes (Black/Brown) for cleaner surgical work vs. slightly more colored musical shaping. Routing is flexible: dynamics can be placed pre- or post-EQ, and the filter/EQ can sidechain the compressor. This is the console sound behind countless Jay-Z, Beyoncé, Usher, and Coldplay records.

## Typical chain position
First insert on a channel — the workhorse front-of-chain processor. On vocals it sits before saturation, de-essers, parallel comp sends, and reverbs. On drums and bass it usually replaces a stack of separate filter/EQ/comp/gate plugins. Default flow is HPF/LPF -> Dynamics -> EQ; engage EQ Pre to flip to HPF -> EQ -> Dynamics when you want compression to react to your EQ moves (e.g., taming a boosted 5 kHz). Use the Filter Sidechain to make the comp duck off boomy lows without actually compressing them.

## Typical settings ranges
- **HPF:** sweepable roughly 20-500 Hz, 18 dB/oct. Vocals 80-120 Hz, kick passthrough 20-30 Hz, snare top 150-200 Hz, OH 200-400 Hz, bass DI off or 30 Hz.
- **LPF:** sweepable to ~22 kHz; pull to 12-15 kHz on bass, 8-10 kHz on muddy room mics.
- **EQ bands:** LF ~30 Hz-450 Hz (shelf/bell), LMF ~200 Hz-2.5 kHz (bell, Q ~0.5-2.5), HMF ~600 Hz-7 kHz (bell, Q ~0.5-2.5), HF ~1.5-16 kHz (shelf/bell). Boosts +/-15 dB typical.
- **Compressor:** Ratio 1.5:1 to 10:1; attack ~1-30 ms; release ~0.1-1.2 s (or Auto); threshold to taste, target 3-6 dB GR on vocals.
- **Expander/Gate:** Threshold ~-60 to 0 dB; range/depth selectable; use 2:1 expansion for natural cleanup, full gate for tight drums.

## Pro moves
1. **EQ Pre for de-essing in the comp:** flip EQ before dynamics, boost HMF +6 dB at 6-8 kHz with Q ~2, and let the comp clamp the sibilance. Then pull the EQ boost back out — the comp now self-de-esses.
2. **Filter sidechain on bass:** route HPF at 120 Hz into the comp sidechain so the sub-fundamentals don't pump the compressor — keeps 808 lows steady while the upper harmonics get glued.
3. **Dual-circuit EQ trick:** use Brown (more analog-colored) on the LF/HF shelves for vibe, Black (cleaner) on LMF/HMF for surgical mud removal. Best of both.
4. **Parallel via mix knob workaround:** duplicate the track, slam the comp 10:1 / -20 threshold, blend underneath the dry for New York-style vocal density.
5. **9000-style "smile" on drum bus:** LF shelf +2 dB @ 60 Hz, LMF -2 dB @ 350 Hz, HF shelf +2 dB @ 12 kHz — the late-90s/2000s sheen.
6. **Expander instead of gate** on tom and vocal cleanup: 2:1 expansion at -40 dB keeps breaths natural while killing room noise.

## Common mistakes
1. Treating it like the British Channel — White is cleaner and less forgiving; aggressive boosts sound thin instead of "warm."
2. Leaving HPF off on busy elements; the 9000 has so much sub headroom you won't hear the buildup until the master bus.
3. Using fast attack (<1 ms) on rap vocals and killing consonant snap. Start at 5-10 ms.
4. Stacking it after another SSL clone — the cumulative VCA character starts sounding glassy/sterile.
5. Forgetting EQ Pre exists. Many "the comp sounds weird" complaints are solved by flipping the routing.

## Engineer associations
Michael Brauer (Coldplay, John Mayer), Manny Marroquin (Rihanna, Kanye), Serban Ghenea (pop bus work), Tony Maserati (Beyoncé, Jay-Z) — all built careers on real SSL 9000 J consoles. Young Guru's Jay-Z mixes are the canonical 9000-on-hip-hop reference.

## Hip-hop / R&B applications
**Lead rap vocal:** HPF 90 Hz, LMF -3 dB @ 300 Hz (mud), HMF +3 dB @ 4 kHz (presence), HF shelf +2 dB @ 10 kHz (air), comp 3:1 / 5 ms attack / 150 ms release / 4-6 dB GR. EQ Pre engaged so the comp tames the 4 kHz boost.
**R&B lead vocal:** HPF 100 Hz (130 Hz on female), LF +1 dB @ 200 Hz body, -2 dB @ 500 Hz, +2 dB @ 4 kHz Q 1.3, +2 dB shelf @ 10 kHz, comp 4:1 / 3 ms / auto / 3-5 dB GR.
**Kick:** HPF 25 Hz, LF +3 dB @ 55 Hz, LMF -4 dB @ 350 Hz, HMF +2 dB @ 4 kHz click, comp 4:1 / 10 ms attack / 100 ms release.
**808:** HPF off, LMF -2 dB @ 250 Hz, LPF 8 kHz, comp 2:1 / 30 ms attack / 300 ms release / 2-3 dB GR for sustain control. Filter-sidechain at 80 Hz so the sub doesn't pump.
**Snare:** HPF 150 Hz, LMF -3 dB @ 600 Hz, HMF +3 dB @ 5 kHz, comp 4:1 / 5 ms / 80 ms, gate threshold -35 dB for tightness.
**Drum bus:** HPF 35 Hz, gentle 2:1 / 10 ms / auto, 1-2 dB GR for glue.

## Sources
- [IK Multimedia White Channel product page](https://www.ikmultimedia.com/products/trwhitechannel/) — official feature list, signal flow, dual-mode EQ description.
- [Sweetwater T-RackS White Channel reviews](https://www.sweetwater.com/store/detail/TRCSWHIC--ik-multimedia-t-racks-white-channel-plug-in/reviews) — engineer impressions on character and use.
- [Sound on Sound: T-RackS 5 MAX review](https://www.soundonsound.com/reviews/ik-multimedia-t-racks-5-max) — confirms SSL-inspired design and dynamics-plus-EQ topology.
- [Plugin Alliance bx_console SSL 9000 J](https://www.plugin-alliance.com/products/bx_console-ssl-9000-j) — SSL 9000 J reference: engineer associations (Brauer, Jay-Z, Beyoncé, Usher), 9000-only expander hold/peak-detect dynamics.
- [Music Guy Mixing: SSL vocal strip settings](https://www.musicguymixing.com/ssl-vocal-strip/) — concrete vocal HPF/EQ/comp starting points (100-130 Hz HPF, 250/500/4k/10k EQ moves).
