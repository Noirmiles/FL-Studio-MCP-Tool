# Waves R-DeEsser

> Phase-compensated adaptive de-esser with split-band surgical mode and wideband transparent mode.

## What it does
Dynamics processor that ducks sibilance (S, T, Sh, Ch) via a tunable side-chain detector. Two modes: **Split** attenuates only the band around the side-chain frequency; **Wideband** ducks the entire signal when sibilance crosses threshold. Phase-compensated crossover prevents comb-filtering artifacts. **Threshold is adaptive** — tracks input energy so the de-esser self-calibrates. Range sets max GR in dB. Frequency is tunable across ~2-16 kHz. **Monitor / Audition** mode solos the side-chain for precise Frequency tuning.

## Typical chain position
Insert on vocal. Two valid placements:
1. **Before the main compressor** — prevents makeup gain from amplifying sibilance. Best for raw vocals with aggressive S's.
2. **After the main compressor** — adaptive threshold tracks the leveled signal. Sound on Sound and most pop/R&B engineers prefer post-comp.

For problem vocals (bright condenser + heavy comp + hi-shelf), use **two instances** — light pre-comp (-2 to -3 dB Range) and surgical post-comp (-4 to -6 dB Range). Always place R-DeEsser **before** any bright EQ boost or air shelf.

## Typical settings ranges
- **Frequency**: 5-7 kHz for male rap (deeper S/T peaks); 7-10 kHz for female R&B; 6-8 kHz for hip-hop hooks. Sound on Sound notes sibilance lives 4-10 kHz.
- **Range**: -3 to -6 dB for transparent control; -6 to -10 dB only on harsh ad-libs or bus material. URM Academy recommends 5-10 dB on rap vocals.
- **Threshold**: Lower = more sensitive. Start mid, pull down until S's round off — the adaptive engine does most of the work.
- **Split mode**: surgical, preserves body. Use when sibilance is narrow-band.
- **Wideband mode**: transparent on bright vocals (no spectral hole), but pumps on dynamic sources.
- **Monitor mode**: engage, sweep Frequency until S's are loudest, then disengage.

## Pro moves
- **Tune with Monitor** — solo side-chain, sweep 4-12 kHz, lock onto harshest band before setting Range.
- **Two-instance strategy** — gentle (-2 dB) pre-comp to protect; precise (-4 to -6 dB) post-comp to catch what comp pushed forward.
- **Split surgical, Wideband transparent** — Wideband better when the whole top is bright and you don't want a notch.
- **Automate Range** only on harsh ad-libs and screamed phrases.
- **Bus de-essing**: ad-lib or vocal bus with -2 dB Range as safety net.
- **Hat/cymbal taming**: overhead or trap hi-hat bus at 7-9 kHz, -3 dB, Split, to dull ticks without losing 12-16 kHz shimmer.

## Common mistakes
- **Over-de-essing → lispy vocal**: -8 dB+ on every S sounds like a speech impediment. Stop when S's stop poking out.
- **Wrong frequency**: Frequency at 4 kHz dulls body without touching the 7 kHz peak. Always tune with Monitor.
- **Wideband on dynamic material**: pumps on non-sibilant syllables — use Split.
- **De-essing after a bright EQ boost**: you're chasing what you just created. De-ess first.
- **Forgetting compression changes sibilance balance**: re-check after every comp change.

## Engineer associations
**Mike Senior** (Mixing Secrets for the Small Studio) treats R-DeEsser as project-studio standard for its phase-compensated split and adaptive threshold. **Bob Clearmountain**'s comp-feeding-side-chain approach is the spiritual predecessor (Sound on Sound). **CLA** and **Manny Marroquin** typically chain de-essing both pre- and post-comp on leads.

## Hip-hop / R&B applications
- **Rap lead vocal (male, SM7B → 1176-style)**: R-DeEsser Split, 6 kHz, Range -3 dB, **before CLA-76** → CLA-76 → second R-DeEsser Split, 7 kHz, Range -4 dB → bright EQ.
- **R&B lead (female, U87)**: R-DeEsser Split, 8 kHz, Range -4 dB → Renaissance Compressor → R-DeEsser Wideband, 9 kHz, Range -3 dB → air shelf.
- **Ad-lib bus**: single R-DeEsser Split, 7 kHz, Range -5 dB, fast — catches yelled "yuh" and "skrr" without dulling body.
- **Trap hi-hat bus**: R-DeEsser Split, 8 kHz, Range -3 dB to tame harsh 8th-note ticks while preserving 12-16 kHz shimmer.
- **Reference levels for placement**: roughly -18 dBFS RMS on the vocal entering R-DeEsser keeps the adaptive threshold in its sweet spot.

## Sources
- [Waves Renaissance DeEsser official user guide (PDF)](https://assets.wavescdn.com/pdf/plugins/renaissance-deesser.pdf) — official manual covering Split vs Wideband, adaptive threshold, Monitor mode.
- [Sound on Sound — Techniques For Vocal De-essing](https://www.soundonsound.com/techniques/techniques-vocal-de-essing) — 4-10 kHz sibilance region, chain position post-comp/post-EQ, Bob Clearmountain side-chain method.
- [URM Academy — Death To Sibilance](https://urm.academy/death-to-sibilance/) — 5-10 kHz side-chain frequency, 5-10 dB reduction range, wideband preference for natural sibilance shape.
- [Mastering.com — How to Use a De-Esser](https://mastering.com/de-essing-vocals/) — male 5-6 kHz, female 7-8 kHz, post-comp post-EQ placement, lispy-vocal warning.
- [KVR — Waves Renaissance DeEsser product page](https://www.kvraudio.com/product/renaissance-deesser-by-waves) — phase-compensated crossover, side-chain monitor, mode list.
