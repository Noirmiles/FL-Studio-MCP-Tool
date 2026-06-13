# FabFilter Pro-DS

> Transparent, intelligent de-esser - the modern default for taming sibilance on rap and R&B vocals without inducing lisp.

## What it does
Pro-DS is a two-knob (Threshold + Range) de-esser with a frequency-aware detector and clean attenuator. **Single Vocal** mode splits sibilance from non-sibilance phonetically - drop Threshold to -INF and every "ess" clamps to the same Range value rather than only the loudest peaks getting ducked. **Allround** mode behaves like a dynamic HF limiter, right for drum buses, full mixes, or non-vocal sources. Side-chain triggering tunes from 2 kHz to 20 kHz, processing is Wide Band (full duck) or Split Band (highs only, optional linear-phase), and lookahead goes up to 15 ms (~10 ms is the vocal sweet spot). Stereo Link is 0-100% with dedicated Mid-only / Side-only modes.

## Typical chain position
Insert on the vocal, typically after the first compressor and before saturation/tone EQ - the comp has levelled peaks, so the de-esser sees a cleaner signal. Modern rap chains often stack two instances: a gentle one early (1-3 dB Range, broad) so the comp isn't chewing sibilance, and a second post-saturation (2-4 dB Range, narrower band) to catch harshness the chain emphasized.

## Typical settings ranges
- **Male rap vocal:** trigger 5.5-7.5 kHz, Single Vocal mode, Range 3-6 dB, Lookahead 10 ms
- **Female R&B vocal:** trigger 6.5-9 kHz (often closer to 7-8 kHz), Single Vocal mode, Range 3-5 dB
- **Threshold (Single Vocal):** drop to -30 dB or even -INF for "every S the same loudness" behavior
- **Threshold (Allround):** set so only the worst sibilance lights up the green meter, Range 4-8 dB
- **Split Band processing:** on for transparency on lead vocals; off (Wide Band) for grit/density on aggressive rap delivery
- **Stereo Link:** 100% on mono vocals; 50-80% on stereo doubles to avoid imaging shifts
- **Oversampling:** 2-4x linear phase when feeding loud saturation or limiting downstream

## Pro moves
- **Split Band + Lookahead 10 ms** on leads: catches the consonant pre-trigger, attenuates only above the crossover, leaves body intact.
- **Two-stage de-essing:** Pro-DS #1 pre-comp at 3 dB Range, #2 post-saturation at 2 dB on a narrower band - cleaner than one 6 dB pass.
- **Mid-only on doubled stacks:** de-ess the center image without dulling the wide stereo S's that give air.
- **Threshold to -INF in Single Vocal:** turns Pro-DS into a sibilance leveler for inconsistent rap takes where some S's are 10 dB hotter than others.
- **Allround on the vocal bus** at 2 dB Range, 7-10 kHz, as a final safety net after the lead+ad-lib group comp.
- **Mouth click control:** narrow trigger to 2-4 kHz in Allround to grab plosive-adjacent clicks EQ can't dynamically handle.

## Common mistakes
- **Range >8 dB:** flattens "T/S/Ch/Sh" together, classic lisp / "thtop" artifact.
- **Trigger <5 kHz:** ducks vowel core and dulls the vocal; sweep while soloing to find the real energy peak.
- **Wide Band on a bright vocal:** every S ducks the whole top end and the vocal pumps dark - use Split Band.
- **Allround on a single vocal:** misses the phonetic split, behaves like a crude HF limiter; use Single Vocal for leads and BVs.
- **De-essing before fixing source tone:** Pro-DS is not a substitute for mic position or a tilt EQ. Fix tone first.

## Engineer associations
Default de-esser for clean modern hip-hop and pop mixers - Sean Divine and Andrew Scheps cite it as a daily driver, and it shows up constantly in Pensado's Place guest chains where transparency matters more than character. Serban Ghenea-style polished pop pairs Pro-DS on the lead with a Waves DeEsser or Sonnox SuprEsser chasing residual harshness post-saturation.

## Hip-hop / R&B applications
- **Drake / PARTYNEXTDOOR melodic rap:** Single Vocal post-CLA-76, trigger 6.5 kHz, Range 4 dB, Split Band, Lookahead 10 ms.
- **Travis Scott layered vocals:** Pro-DS on each stem, Mid-only on the doubles bus so the wide Antares stack stays airy.
- **Female R&B (SZA / Summer Walker register):** trigger 7.5-9 kHz, Range 3 dB, Single Vocal; second instance at 5 kHz / 2 dB for "sh" and breath fricatives.
- **Trap ad-libs:** Allround + Wide Band + 2 dB Range as last insert pre-print bus, keeps screams off the limiter ceiling.
- **Clean rap lead (Kendrick / J. Cole):** stage 1 at 3 dB pre-LA-2A, stage 2 at 2 dB post-Decapitator, both Split Band.

## Sources
- https://www.fabfilter.com/help/pro-ds/using/basiccontrols - official manual; Single Vocal vs Allround, 2-20 kHz trigger range.
- https://www.fabfilter.com/help/pro-ds/using/advancedcontrols - lookahead up to 15 ms, stereo link, Mid/Side, Wide vs Split Band.
- https://www.soundonsound.com/reviews/fabfilter-pro-ds - SoS review on transparent character and two-knob workflow.
- https://www.musicguymixing.com/vocal-sibilance/ - 3-6 dB GR target, 6.5 kHz reference, lisp avoidance.
- https://gearspace.com/board/rap-hip-hop-engineering-and-production/587320-vocals-de-ess-then-compress-compress-first.html - engineer discussion on dual de-esser serial chains for rap vocals.
