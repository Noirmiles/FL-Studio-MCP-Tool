# bx_townhouse Buss Compressor

> Hand-built 1978 Townhouse mod of the pre-G SSL bus compressor, with sidechain HPF and parallel mix added.

## What it does
Emulates the one-of-a-kind hardware compressor built in 1978 by Townhouse Studios (London) using individual SSL console parts bought directly from SSL after SSL refused to sell a standalone unit. Topology predates the SSL G-series center-section bus comp that nearly every other "SSL glue" plugin models, so the sound is darker and more colored than the stock G: slower, fatter VCA bite, more low-mid weight, more forgiving transient grab. Brainworx added utilities the hardware never had - sidechain HPF, dry/wet Mix, Headroom (V-Gain) trim, Auto-Fade.

## Typical chain position
Insert on drum bus, master bus, or a parallel aux. After tone-shaping EQ/saturation, before any final brickwall limiter. For parallel crush, instance on a stereo aux post-fader and blend under the dry bus.

## Typical settings ranges
- **Attack (stepped):** 0.1 / 0.3 / 1 / 3 / 10 / 30 ms. Glue = 10-30 ms. Drum punch = 3-10 ms. Smash = 0.1-1 ms.
- **Release (stepped):** 0.1 / 0.3 / 0.6 / 1.2 s / Auto. Mix bus = Auto or 1.2 s. Drums = 0.3-0.6 s. Trap smash = 0.1-0.3 s.
- **Ratio:** 2:1 (glue), 4:1 (drum bus / aggressive 2-mix), 10:1 (parallel crush, kick-room).
- **Sidechain HPF:** sweepable ~30-300 Hz. 60-90 Hz for 2-mix glue (kick + 808 ducking control), 90-150 Hz for rock/pop drum bus, 150-300 Hz for trap drum buss when 808 lives on its own chain.
- **Mix (dry/wet):** 100% = full insert. 60-85% for drum bus. 30-50% for NY parallel under dry signal.
- **Gain Reduction targets:** 1-2 dB glue, 3-5 dB drum bus, 6-10 dB parallel crush.
- **Headroom / V-Gain:** trims input into the VCA without changing output - drive for color, back off for clean glue.

## Pro moves
1. **SC HPF at 60-90 Hz on the 2-mix** stops kick/808 from modulating GR; comp breathes with snare/vox, not sub.
2. **Auto release + 30 ms + 2:1 + 1-2 dB GR** is the classic "did anything happen?" glue setting.
3. **Drum bus: 4:1, 10 ms, 0.3 s, HPF 100 Hz, Mix 75%** preserves snare crack while the wet path glues the kit - use Mix instead of slower attack.
4. **Parallel smash aux: 10:1, 0.1 ms, 0.1 s, Mix 30-40%** under dry drum bus - room and weight without losing transients.
5. **Drive Headroom hot, pull output back** to push the VCA into its colored region - more harmonic density at the same GR.
6. **A/B against bx_console G**: if the G feels sterile, Townhouse usually wins on rock, soul, live-tracked R&B.

## Common mistakes
1. **No SC HPF on the master bus** - kick/808 modulates the whole mix; pumping you blame on the comp.
2. **Fast attack (0.1-1 ms) on a 2-mix** - kills snare/vocal transients. Save fast attacks for parallel paths.
3. **Chasing 4-6 dB GR for "glue"** - this comp glues at 1-2 dB. More than 3 dB usually means you needed a clipper/limiter.
4. **Ignoring the Mix knob** - 100% wet at fast attack when 60% wet would have kept the punch.
5. **Treating it like the G** - Townhouse is darker and slower; G/Waves SSL recall settings will sound dull. Re-dial, don't recall.

## Engineer associations
The hardware lived in Townhouse Studio 1 - associated with Hugh Padgham (Phil Collins, Genesis, The Police, XTC, Peter Gabriel), Steve Lillywhite, and sessions for Queen, Sting, Muse, Oasis, Coldplay, Ozzy Osbourne. Note: the "In The Air Tonight" gated-drum sound came from the SSL 4000 B talkback mic + reverb gate, not this comp - but this comp was on the bus for countless Townhouse records.

## Hip-hop / R&B applications
- **Trap drum bus glue:** 4:1, 10 ms, 0.3 s, SC-HPF 150 Hz, Mix 80%, 3-4 dB GR. 808 stays on its own chain.
- **2-mix glue, 808 preserved:** 2:1, 30 ms, Auto, SC-HPF 90 Hz, Mix 100%, 1-2 dB GR. HPF is what makes this work - 808 fundamental no longer drives the detector.
- **Parallel drum smash (R&B / boom-bap):** aux, 10:1, 0.1 ms, 0.1 s, Mix 40% under dry drum bus.
- **Vocal bus (rap):** 4:1, 3 ms, 0.3 s, SC-HPF 120 Hz, Mix 60-70%, 2-3 dB GR. Keeps consonants intact.
- **Sample bus (chops + drums):** 2:1, 10 ms, Auto, Mix 100%, 1-2 dB GR for tape-feel cohesion under modern 808s.

## Sources
- https://www.plugin-alliance.com/products/bx_townhouse-buss-compressor - official: 1978 build history, Townhouse/SSL component deal, plugin-only features (SC HPF, Mix, Headroom, Auto-Fade).
- https://midi-audio-expert.com/brainworx-bx_townhouse-buss-compressor-quick-start-presets-audio-demos/ - stepped attack/release/ratio values and preset starting points.
- https://www.kvraudio.com/product/brainworx-bx_townhouse-by-plugin-alliance - confirms pre-G "early SSL bus" topology; engineer/artist list.
- https://www.sweetwater.com/insync/dissecting-the-phil-collins-drum-sound/ - Padgham/Townhouse Studio 1 lineage; separates "In The Air Tonight" talkback sound from the bus comp.
