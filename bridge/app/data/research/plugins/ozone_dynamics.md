# iZotope Ozone Dynamics

> Surgical multiband dynamics for the master bus - the clean Swiss-army knife when your 808 fights the kick.

## What it does
Ozone Dynamics is the multiband compressor/limiter/gate inside Ozone (Standard/Advanced). It splits the signal into up to 4 frequency bands via linear-phase crossovers, then runs an independent Gate -> Compressor -> Limiter chain per band, with Peak / RMS / True Envelope detection, a detection filter (highpass or tilt) for relative-loudness sensing, parallel mix per band, and Stereo/Mid/Side/L/R modes. Character is transparent and "digital-clean" - it is a precision tool, not a vibe box like the Vintage Compressor. Ratios below 1.0:1 flip stages into upward compression / expansion, which is its hidden superpower.

## Typical chain position
Insert on the 2-bus, after EQ (subtractive) and before Maximizer. In Ozone's signal flow most engineers place Dynamics post-EQ / post-Exciter so the multiband acts on the corrected tonal balance. On a hip-hop master it commonly sits between Equalizer and Stabilizer/Maximizer. Use on individual buses too (drum bus, vocal bus) - not just mastering.

## Typical settings ranges
- Bands: 3 for glue, 4 for surgical 808/sub work
- Crossovers (4-band hip-hop): ~80-120 Hz (sub), ~250-400 Hz (low-mid mud), ~2.5-3 kHz (presence/sibilance)
- Ratio (glue): 1.5:1 to 2:1 across all bands
- Gain reduction target: 1-2 dB per band, max 3 dB
- Attack: 10-30 ms on lows (let kick transient through), 1-10 ms on mids, 0.5-5 ms on highs
- Release: 100-300 ms on lows, 50-150 ms mids, 30-80 ms highs (program-dependent)
- Knee: 6-12 dB soft for glue, 0-3 dB for surgical taming
- Detection: RMS for level/glue, Peak for transient catching, True Envelope to avoid RMS aliasing on dense low end
- Detection filter highpass: 60-100 Hz to stop kicks from triggering full-band ducking
- Upward compression: ratio 0.5:1 to 0.8:1, threshold tuned bottom-up

## Pro moves
1. **Delta-mode threshold tuning**: solo "Delta" to hear only what is being reduced - lower each band's threshold until you JUST hear the kick thump / vocal sibilant / cymbal, then back off 1 dB.
2. **Per-band release shaping**: stagger releases (low slow, high fast) to create natural groove movement instead of pumping.
3. **Mid/Side multiband**: compress the Mid channel below 150 Hz harder than Side - centers the sub-bass and prevents stereo 808 wobble on club systems.
4. **Upward compression on the 400 Hz-2 kHz band** (ratio ~0.7:1, threshold low) to push body/warmth up under hip-hop vocals without re-EQing.
5. **Detection-filter tilt** to bias compression toward upper-mid energy - acts like a transparent de-harsher across the master.
6. **Parallel per band** at 30-50% wet on the low band - retains transient slap while controlling sustain of the 808.

## Common mistakes
1. Over-compressing the low band (>4 dB GR) - kills 808 weight and creates pumping on every kick.
2. Same attack/release on all bands - sounds static, removes groove.
3. Using Peak detection on a dense low end - causes audible distortion; switch to RMS or Envelope.
4. Forgetting the detection-filter highpass - low-frequency energy modulates the high band's gain reduction and creates ducking artifacts.
5. Treating it like Vintage Comp for "glue" - Dynamics is too clean for color; reach for Vintage Compressor instead and use Dynamics for control.

## Engineer associations
Chris Athens, Joe LaPorta, and Jonathan Wyner (iZotope's chief mastering advisor) have all demoed Ozone Dynamics workflows. Luca Pretolesi (Diplo, Major Lazer) uses Ozone modules including Dynamics for EDM/hip-hop hybrid masters. Reid Stefan publicly champions Ozone on trap/hip-hop masters.

## Hip-hop / R&B applications
- **808 vs kick clash**: 4-band, low crossover at 90 Hz, low band ratio 2:1, attack 20 ms, release 180 ms, GR 1.5-2 dB only on the sub band - tightens 808 sustain so the kick transient pokes through.
- **Sibilant vocal layers in master**: high band crossover at 5.5 kHz, ratio 3:1, attack 1 ms, release 60 ms, threshold tuned for 1-2 dB GR only on harsh consonants - master-bus de-essing without dulling cymbals.
- **2-bus glue on a trap master**: 3 bands, crossovers 150 Hz / 2 kHz, all ratios 1.8:1, GR 1 dB per band, RMS detection, soft 9 dB knee - cohesion without squashing the drop.
- **R&B vocal/sub balance**: Mid-only compression below 120 Hz at ratio 2.5:1 centers the kick and 808, while leaving wide synth pads in the Side untouched.

## Sources
- https://www.izotope.com/en/learn/multiband-compression-in-action.html - real-world Ozone Dynamics case studies with crossover/threshold settings (KiSMiT 120 Hz kick control at 0 ms attack, -12 dB threshold).
- https://www.izotope.com/en/learn/advanced-mastering-tips - upward expansion/compression workflow with attack 0.5-10 ms, release 50-100 ms, Delta-mode threshold tuning, Link Bands technique.
- https://www.izotope.com/en/learn/how-to-use-compression-in-mastering - mastering-context ratios, glue vs control, GR targets.
- https://www.izotope.com/en/learn/rulebreakers-how-to-use-ozone-modules-for-mixing-and-production.html - using Dynamics on individual buses, dynamic EQ vs multiband decisions.
- https://www.sonarworks.com/blog/learn/pro-mastering-tips-compression-pt-ii-multiband-compression - multiband mastering principles, per-band release strategy.
- https://mymixlab.com/Courses/Course/9164 - Luca Pretolesi high-frequency limiting / de-essing in mastering context.
