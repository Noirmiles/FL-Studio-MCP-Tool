# Waves CLA-2A

> Slow, program-dependent optical leveler for smoothing vocals and bass — set it and forget it.

## What it does
The CLA-2A is Waves' Chris Lord-Alge-endorsed emulation of the Teletronix LA-2A tube optical leveling amplifier. Gain reduction is performed by a T4 electro-optical cell (electroluminescent panel + cadmium-sulfide photoresistor), which produces a fixed ~10 ms attack and a two-stage program-dependent release (~60 ms for the first 50% of recovery, then 1–15 s for the remainder, depending on signal duration and depth of GR). Ratio is frequency- and program-dependent: ~3:1 in Comp mode, approaching infinity:1 in Limit. The signal path adds tube and transformer harmonic color. There are no attack, release, ratio, or threshold knobs — only Peak Reduction (input to the sidechain) and Gain (makeup).

## Typical chain position
Insert on the channel, post-EQ on vocals, almost always after a faster comp (CLA-76 / 1176) for serial compression: the 1176 catches transients with a fast attack, the CLA-2A levels the average. Also runs solo on bass DI, electric guitar, and as a vocal bus glue compressor. Not for the mix bus — too slow.

## Typical settings ranges
- **Peak Reduction**: 30–50 is the common working range; default is 46. Scale is non-linear (modeled), so small moves can cause large GR jumps.
- **Gain reduction target**: 2–4 dB on vocals after a 1176, 4–6 dB standalone on vocals, 3–6 dB on bass DI.
- **Gain (makeup)**: dial to match bypassed level; usually 4–8 dB to compensate.
- **Comp / Limit switch**: Comp (~3:1) for vocals and sung material; Limit (∞:1) for bass DI, kick, snare, or anywhere you need firmer peak control.
- **Attack**: fixed ~10 ms.
- **Release**: program-dependent, ~60 ms initial / 1–15 s tail.

## Pro moves
- **Serial after CLA-76**: 1176 set "all-buttons" or 4:1 grabbing 3–5 dB of peaks, then CLA-2A adding 2–4 dB of smooth leveling. Standard CLA/Brauer rap and rock vocal move.
- **Bass DI in Limit mode**: 4–6 dB GR locks low-end energy without killing pick or finger transients; transformer adds weight.
- **Parallel on drum bus**: heavy GR (8–10 dB), Comp mode, blend underneath dry for thickness without losing snap.
- **Ride Peak Reduction for level rides**: automate Peak Reduction instead of fader to keep tone consistent as you push quiet phrases up.
- **Vocal bus glue**: instance across a stacked vocal bus at 1–2 dB GR to lock backgrounds to the lead.
- **Stack two CLA-2As**: 2 dB each instead of 4 dB on one — smoother release behavior, less pumping.

## Common mistakes
- Driving Peak Reduction past 60 expecting transparency — release stalls, vocals pump, sibilance flares.
- Using it as a transient catcher on snare, hi-hat, or rap consonants — the 10 ms attack lets initial peaks through; use an 1176 first.
- Ignoring the long release tail under fast verses — GR never fully recovers, sound gets squashed and dull.
- Stacking CLA-2A → CLA-2A → CLA-2A without staging — cumulative slow release smears the rhythmic feel.
- Treating Comp/Limit as interchangeable — Limit is firmer on bass and drums; Comp is the vocal default.

## Engineer associations
- **Chris Lord-Alge**: 1176 → LA-2A serial on lead vocals is his documented default; began at Sugarhill Records mixing "Rapper's Delight" and "The Message."
- **Michael Brauer**: multi-bus vocal compression often terminates in an LA-2A for averaging.
- **Tony Maserati / Serban Ghenea**: LA-2A on R&B lead and background vocal buses for cohesion.

## Hip-hop / R&B applications
- **Lead rap vocal**: Pultec-style low-cut → CLA-76 (4:1, fast attack, 3–5 dB GR) → CLA-2A (Comp, PR ~35, 2–3 dB GR) → de-esser → EQ.
- **R&B sung lead**: CLA-76 (4:1, 4 dB GR) → CLA-2A (Comp, PR ~40, 3–4 dB GR) → Renaissance DeEsser → SSL-style EQ → reverb/delay sends.
- **Bass DI (808 live bass / synth bass DI)**: CLA-2A (Limit, PR ~45, 4–6 dB GR) → sat/amp sim → EQ. Locks sub energy before saturation.
- **Vocal bus (lead + ad-libs + doubles)**: CLA-2A across the bus, Comp, 1–2 dB GR, for cohesion.
- **Hook background stack**: CLA-2A on the BGV bus, 2–3 dB GR, glues harmonies into a pad.

## Sources
- [Waves CLA-2A User Guide (official PDF)](https://assets.wavescdn.com/pdf/plugins/cla-2a-compressor-limiter.pdf) — Peak Reduction range, defaults, Comp/Limit ratios.
- [Universal Audio: History of the Teletronix LA-2A](https://help.uaudio.com/hc/en-us/articles/215779663-A-History-of-the-Teletronix-LA-2A-Leveling-Amplifier) — T4 cell behavior, ~10 ms attack, program-dependent release timing.
- [Nail The Mix: The 1176 Into LA-2A Trick](https://www.nailthemix.com/the-1176-into-la-2a-trick-how-to-stack-vocal-compressors) — serial vocal compression workflow.
- [Pro Audio Files: 1176 into LA-2A on Vocals](https://theproaudiofiles.com/video/compression-basics-1176-into-la-2a-on-vocals-cl1-b-on-keyboards/) — gain staging and GR targets.
- [Gearspace: LA-2A Limit vs Compress](https://gearspace.com/board/so-much-gear-so-little-time/776746-la2a-limit-vs-compress.html) — practical Comp/Limit choice on bass and drums.
