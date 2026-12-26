# FabFilter Pro-C 2

> Surgical, transparent digital compressor with eight switchable character styles.

## What it does
Pro-C 2 is a single-band digital compressor that swaps detector and knee behavior across eight styles: **Clean** (transparent feedforward default), **Classic** (feedback algorithm, smoother and more musical, go-to for parallel), **Opto** (slow, level-dependent, program-dependent release), **Vocal** (auto-knee + auto-ratio, behaves like a leveller), **Mastering** (transparent, low harmonic distortion, fast transient catch), **Bus** (gentle glue for drum/mix bus), **Punch** (analog-style, exaggerates transients), and **Pumping** (over-the-top GR recovery for EDM-style sidechain). It is not an analog emulation and has almost no inherent color - it lives or dies by its sidechain EQ, lookahead (up to 20 ms), auto-release, hold, range, and per-instance oversampling (up to 4x).

## Typical chain position
Insert for level control; send/aux for parallel ("New York"). Standard order is **subtractive EQ -> Pro-C 2 -> tonal EQ**, since cutting mud before the detector prevents low-end pumping. For serial vocal chains, **Vocal** style first (1-3 dB GR, leveller) followed by **Classic** or **Clean** (3-6 dB GR, peak control) - smaller bites at each stage sound more natural than one heavy hit.

## Typical settings ranges
- **Rap lead vocal (peak control):** Classic or Clean, ratio 3:1-4:1, attack 5-15 ms, release 40-100 ms (or Auto), 3-6 dB GR, knee 6-12 dB.
- **Rap vocal leveller (stage 1):** Vocal style, auto knee/ratio, threshold for 1-3 dB GR, release Auto.
- **Sung R&B vocal:** Opto, ratio 2:1-3:1, attack 10-30 ms, release 150-300 ms, 2-4 dB GR, soft knee.
- **Parallel ("smash") vocal/drum bus:** Classic, ratio 10:1+, attack 0.5-5 ms, release 60-100 ms, 10-15 dB GR, mix 30-50%.
- **Drum bus glue:** Bus, ratio 2:1, attack 10-30 ms, release Auto or 100-200 ms, 2-4 dB GR.
- **808/sub bass control:** Clean, ratio 3:1-4:1, attack 10-20 ms, release 80-150 ms, 2-5 dB GR, sidechain HPF at 60 Hz.
- **Kick-ducked bass (sidechain):** Pumping or Classic, ratio 4:1-10:1, attack 1-5 ms, release 80-200 ms, 4-8 dB GR, external SC from kick with HPF 80-200 Hz.
- **Mix bus:** Mastering or Bus, ratio 1.5:1-2:1, attack 30 ms, release Auto, 1-2 dB GR, 2x-4x oversampling on.

## Pro moves
- **Sidechain HPF at 80-150 Hz** on anything with kick/808 energy - the single biggest "why is my comp breathing" fix.
- **Lookahead 1-5 ms** on vocals/drums to catch transients without slowing attack (adds latency - bypass in tracking).
- **Auto release** on dynamic rap vocals - handles fast consonants and held syllables without choking on either.
- **Hold** (a few ms) to stop re-triggering on fast transients - useful on hi-hats and snare bleed.
- **Range knob** to cap maximum GR for safety-net leveling that never crushes.
- **Audition the sidechain** (headphone icon) to hear what's triggering the detector - fastest way to dial in SC EQ.

## Common mistakes
- Driving 8-10 dB GR through one stage on a rap vocal instead of stacking two stages of 3-4 dB each.
- Leaving sidechain HPF off, then blaming the kick for "pumping the mix."
- Using **Vocal** style as a peak limiter - its 100:1 internal ratio is for leveling, not catching peaks.
- Slamming **Pumping** on a full mix bus expecting "glue" - it's a creative effect, not a bus comp.
- Mixing into oversampling-off then enabling 4x at mastering, which subtly changes the curve.

## Engineer associations
Near-universal adoption among modern ITB mixers; appears in published sessions and tutorials from **Andrew Scheps**, **Luca Pretolesi** (Studio DMI), and **Sean Divine** (rap vocal chains built around FabFilter). It is rarely the "character" comp - it sits next to 1176/LA-2A emulations rather than replacing them.

## Hip-hop / R&B applications
- **Rap lead vocal chain:** Pro-Q 3 (subtractive) -> Pro-C 2 Vocal (2 dB GR) -> 1176-style emulation (3-4 dB GR) -> Pro-C 2 Classic (3 dB GR, peak control) -> Pro-Q 3 (tonal).
- **R&B vocal:** Pro-C 2 Opto, 2:1, slow attack, 2-3 dB GR for sustained dynamics without pumping.
- **808 bus:** Clean, 3:1, SC HPF 60 Hz, 3 dB GR to tame note-to-note level variance.
- **Drum bus:** Bus, 2:1, attack 30 ms, release Auto, 2 dB GR for cohesion under trap hats and snares.
- **Parallel drum smash:** Classic, 10:1, attack 1 ms, release 80 ms, 12 dB GR, blended 30-40%.
- **Kick/808 sidechain duck:** Pumping, external SC from kick, HPF 100 Hz, 4-6 dB GR.

## Sources
- https://www.fabfilter.com/help/pro-c/intro/fabfilterproc2 - Official Pro-C 2 manual, style descriptions and feature reference.
- https://www.blackghostaudio.com/blog/how-to-apply-sidechain-compression-using-fabfilters-pro-c-2 - Sidechain settings and HPF guidance for kick/bass ducking.
- https://songmixmaster.com/how-to-use-fabfilter-pro-c2-for-parallel-compression - Parallel compression settings (Classic style, 10:1, fast attack, mix blending).
- https://musictech.com/reviews/fabfilter-pro-c-2-review/ - Style-by-style use case review (Mastering, Pumping, Punch, Bus, Vocal).
- https://seandivine.com/mixing-rap-vocals-free-fabfilter-presets/ - Rap vocal chain context using Pro-Q 3 + Pro-C 2.
