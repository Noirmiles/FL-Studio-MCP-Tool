# IK Multimedia T-RackS Bus Compressor

> SSL 4000 G-bus VCA emulation - the "glue" compressor for drum bus and 2-bus.

## What it does
A component-modeled emulation of the SSL 4000 G-series center-section bus compressor - the VCA design that defined "glue" compression from the 80s through modern pop, rock, and hip-hop. It pulls disparate elements into a cohesive whole by gently riding peaks with a soft-knee VCA, adding a subtle midrange forwardness and rhythmic pump that makes mixes feel finished. IK's version adds a Grit knob (drive-style harmonic saturation), a Mid/Side mode, and a sidechain HPF that the original hardware lacked.

## Typical chain position
- **2-bus / master bus:** last or second-to-last dynamics stage, before a finalizing limiter and any tone-shaping EQ for color. Usually after a slower opto/FET stage if you're stacking.
- **Drum bus:** insert across the drum subgroup, often after corrective EQ and before any parallel saturation return.
- **Vocal stack bus:** after a 1176-style fast comp for series control, providing glue across the stacked layers.
- Rarely used as a send - it's a series/insert tool.

## Typical settings ranges
- **Ratio:** 1.5:1, 2:1, **4:1** (default workhorse), 10:1 (drum smash)
- **Attack:** 0.1, 0.3, 1, 3, **10 ms** (classic glue), 30 ms (max punch retention)
- **Release:** 0.1, 0.3, 0.6, 1.2 s, **Auto** (program-dependent, the iconic setting)
- **Threshold:** -20 to +20 dB - dial for 1-3 dB GR on the 2-bus, 3-6 dB GR on drum bus
- **Sidechain HPF:** off, 60, **150**, 250, 500 Hz - 60-150 Hz protects sub/kick; 250-500 Hz for aggressive mid-trigger pumping
- **Makeup gain:** -5 to +15 dB - match input/output by ear with VU
- **Grit:** subtle drive; pull back to 10-20% on 2-bus, push 30-50% on drum bus
- **Classic "glue" preset:** 4:1, 10 ms attack, Auto release, SC HPF 60-150 Hz, threshold for 2 dB GR on peaks

## Pro moves
1. **Sidechain HPF on the 2-bus:** Engage 150 Hz so the kick and 808 don't trigger the comp every downbeat - keeps low end stable while the comp glues the upper-mids.
2. **Two-stage stacking:** Run the Bus Compressor for tone/glue (4:1, 10 ms, 1-2 dB GR) into a more transparent VCA or limiter for level - get the SSL character without overcompressing.
3. **Parallel drum smash:** Aux send a copy of drums into Bus Comp set to 10:1, 0.1 ms attack, 0.1 s release, 8-10 dB GR. Blend 20-40% under the dry drums for thickness.
4. **M/S mode for stereo width:** Compress the Side channel harder than Mid (or vice versa) - tightens the center of a hip-hop mix while letting the stereo elements breathe.
5. **Grit for aggression:** On a trap drum bus, push Grit to add harmonic teeth that survives streaming codecs.
6. **Auto release as a feature:** On dense mixes with 808s, Auto release reacts to program material more musically than fixed times - leave it there and adjust threshold instead.

## Common mistakes
1. **Too much GR on the 2-bus.** More than 3-4 dB and the mix starts pumping audibly and losing depth. Aim for 1-3 dB on peaks.
2. **Fast attack on the master bus.** 0.1 or 0.3 ms kills drum transients and flattens the mix. Stay at 10-30 ms unless you specifically want pump.
3. **No sidechain HPF on hip-hop / R&B.** 808s and kicks will whip the entire mix - always engage at least the 60 Hz HPF for low-end-heavy genres.
4. **Cranking Grit on the 2-bus.** It's not a saturator replacement; heavy Grit muddies the mix. Use sparingly on the master.
5. **Dialing GR by meter, not ears.** The VU is for reference - A/B with bypass-matched gain to actually hear what it's doing.

## Engineer associations
The SSL G-bus circuit is the most-used 2-bus compressor in modern music. Michael Brauer, Chris Lord-Alge, Tony Maserati, Serban Ghenea, Mike Dean, and !llmind all rely on G-bus style processing for cohesion. In hip-hop specifically, the SSL comp on the drum bus is foundational to the sound of Dr. Dre, Mike Dean (Travis Scott, Kanye), and most major-label trap mixers.

## Hip-hop / R&B applications
- **Trap drum bus:** 4:1, 10 ms, Auto release, SC HPF 60 Hz, threshold for 3-4 dB GR. Adds snap to claps and ties hats/snare/kick together. Grit at 20-30% for analog teeth.
- **2-bus glue under 808s:** 2:1 or 4:1, 30 ms attack, Auto release, SC HPF 150 Hz, 1-2 dB GR. HPF is non-negotiable so the 808 doesn't trigger the comp.
- **Vocal stack bus (R&B harmonies):** 4:1, 3 ms, 0.3 s release, 2-3 dB GR - glues 8-16 stacked layers into a single texture.
- **Parallel "New York" drums:** 10:1, 0.1 ms, 0.1 s release, 8 dB GR on an aux. Blend in 25% for that crushed boom-bap thickness behind dry drums.
- **Master bus chain:** EQ -> Bus Compressor (4:1, 10 ms, Auto, 1-2 dB) -> clipper -> limiter.

## Sources
- [IK Multimedia - Bus Compressor product page](https://www.ikmultimedia.com/products/trbuscomp/) - official spec sheet listing ratios, attack/release values, HPF frequencies, Grit and M/S features.
- [Penny Cool - The SSL 4000 Bus Compressor](https://penny.cool/tips-and-techniques/the-ssl-4000-bus-compressor/) - settings recipes for mix bus, drum bus, and parallel use with sidechain HPF guidance.
- [DopeTrackz - SSL Native Bus Compressor 2 Review (Hip-Hop focus)](https://dopetrackz.com/ssl-native-bus-compressor-2-review/) - hip-hop/R&B specific applications: 808 management, vocal stacks, trap drum bus.
- [Nail The Mix - SSL bus compressor settings for mix glue](https://www.nailthemix.com/andrew-wade-master-bus-compression) - attack/release/ratio rationale for the glue setting.
- [Sound on Sound - IK Multimedia T-RackS review](https://www.soundonsound.com/reviews/ik-multimedia-t-racks) - character notes: warm, musical, doesn't pump unless pushed.
