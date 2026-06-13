# Waves CLA Vocals

> Chris Lord-Alge's signature "radio-ready vocal in 30 seconds" channel strip — five colored faders, no surgical controls.

## What it does
All-in-one vocal channel emulating CLA's mix-bus approach. Five fader banks — **Bass**, **Treble**, **Compress**, **Reverb**, **Delay** — each ±10 in 0.1 steps, each with a four-position color selector (Clear bypasses; Green/Blue/Red pick a flavor). Bass: Sub / Lower / Upper shelves. Treble: Bite / Top / Roof shelves. Compress: Push / Spank / Wall (light → aggressive → near-limiting). Reverb: Tight / Large / Chamber. Delay: tempo-synced taps (slap / eighth / quarter, host-BPM locked). **Sensitivity** sets analog drive; **Input/Output** meter -26 to 0 dBFS; **Output** trims makeup. Voicings are named ("Roof", "Top") rather than printing Hz so users mix by ear.

## Typical chain position
Insert, after high-pass / corrective EQ and optionally a clean leveling comp like CLA-76 or Renaissance Vox. CLA Vocals has **no de-esser and no gate** — handle both upstream. It's a color/finishing box. Many engineers use it as the *first* sound-shaping step to set vibe, then refine with surgical tools after.

## Typical settings ranges
- **Sensitivity**: dial until the LED sits near "optimal" on sustained phrases; CLA's preset starting points expect roughly -18 to -12 dBFS RMS in.
- **Bass fader**: start ±2 to ±4. Sub = below ~120 Hz weight (rap low-end body), Lower = ~200 Hz warmth, Upper = ~400 Hz chest. Cuts (-) are valid for thinning crowded rap mids.
- **Treble fader**: +2 to +5 is the common air range. Bite ≈ 3-5 kHz presence, Top ≈ 8-10 kHz air, Roof = upper shelf shine.
- **Compress fader**: 2-5 hits ~3-6 dB GR on Push; Spank gets pumpy fast above 4; Wall above 6 is squashed-on-purpose.
- **Reverb fader**: keep under 3 on lead rap; 3-5 for R&B. Tight = short plate-ish, Large = hall-ish, Chamber = mid-decay vocal chamber.
- **Delay fader**: under 2 for subtle slap; sync to host tempo.
- **Output**: re-match bypassed loudness so A/B isn't biased by level.

## Pro moves
- Use as **final character stage** after corrective EQ + CLA-76, Reverb/Delay set to Clear so only EQ/comp color is engaged.
- **Bypass internal Reverb/Delay**, send to dedicated bus FX — independent automation, sidechain-duckable verb.
- **A/B Compress modes**: Push for sung hooks, Spank for melodic rap, Wall for hyped ad-libs.
- **Treble = Top** substitutes for a high-shelf exciter on dull SM7B / U87 captures.
- **Automate Reverb fader up 2-3 ticks** on the last word of a chorus line for a tail throw.
- Run a **second instance in parallel** at Wall blended underneath for NY-style smash.

## Common mistakes
- Treating it as transparent — every section colors even at "0" because Sensitivity drives the analog model.
- Stacking on an already-mixed vocal print (double-coloring → mud + hiss).
- Leaning on internal Reverb in a busy hip-hop mix; gets washy against 808s.
- **Doubling compression** with a downstream CLA-76 without re-checking GR — easy to over-squash.
- Ignoring hiss; multiple instances stack noticeable noise into the master.
- Using factory artist presets as final settings instead of starting points.

## Engineer associations
**Chris Lord-Alge** (Green Day, Muse, MCR) designed it; the CLA Artist Signature line was co-developed with Waves and reviewed in *Sound on Sound*. Greg Wells endorsed it ("great vocal sound in thirty seconds"). Not a hip-hop tool by origin, but adopted widely for rap/R&B for its speed.

## Hip-hop / R&B applications
- **Rap lead**: HPF 80 Hz → de-esser → CLA-76 (Blue, 4-6 dB GR) → **CLA Vocals** (Bass Sub +2, Treble Bite +3, Compress Push 2, Reverb Clear, Delay Clear) → vocal bus.
- **Melodic rap / Auto-Tune hook**: pitch correction → CLA Vocals (Treble Top +4, Compress Spank 3, Reverb Tight 2, Delay slap 1.5) → bus.
- **R&B lead**: clean comp → CLA Vocals (Bass Lower +2, Treble Top +3, Compress Push 2, Reverb Chamber 3) + parallel slap-back send.
- **BGV / doubles quick-print**: one instance across the BGV bus with Compress Wall 4 and Treble Roof +2 to glue stacks fast.
- **Ad-lib bus**: Wall 5, Bite +4, Delay 1/8 note 2 for thrown-back hype lines.

## Sources
- [Waves CLA Vocals official user guide (PDF)](https://assets.wavescdn.com/pdf/plugins/cla-vocals.pdf) — control ranges, color mode names, Sensitivity behavior.
- [Manualzz mirror of CLA Vocals owner's manual](https://manualzz.com/doc/56110165/waves-cla-vocals-owner-s-manual) — text-extracted parameter reference (±10 ranges, defaults).
- [Sound on Sound — Waves CLA Artist Signature Collection review](https://www.soundonsound.com/reviews/waves-cla-artist-signature-collection) — independent review of the CLA series design philosophy.
- [Stock Music Musician — CLA Vocals review](https://www.stockmusicmusician.com/blog/waves-cla-vocal-plugin-review-easy-mode-for-decent-vocals) — practical workflow notes, missing de-esser/gate caveat, Greg Wells quote.
- [Gearspace thread — CLA Vocals on rap/hip-hop](https://gearspace.com/board/rap-hip-hop-engineering-and-production/1095881-anyone-ever-use-cla-vocals-plugin.html) — engineer commentary on hiss buildup and hip-hop usage.
