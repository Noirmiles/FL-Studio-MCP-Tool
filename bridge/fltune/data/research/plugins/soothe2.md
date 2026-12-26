# Soothe2 (oeksound)

> Dynamic, multi-band resonance suppressor that hunts harshness in real time without static EQ scars.

## What it does
Soothe2 is a dynamic resonance suppressor: it scans the spectrum and pulls down peaks that become resonant relative to the surrounding signal, only when and where those resonances occur. It is not a de-esser (de-essers compress a single fixed band) and not a static EQ. Soothe2 places narrow, level-dependent notches that move with the signal, so a vocal phrase that is dark on one word and harsh on the next gets touched only where it spikes. Signature character: smoother, less fatiguing top end with body and air mostly intact when used conservatively.

## Typical chain position
Insert, post-compression and post-EQ, before reverb/delay sends. Post-comp lets Soothe see the peaks the listener will actually hear; pre-reverb keeps resonances out of the tail. It is CPU-heavy (look-ahead + dynamic notches), so use it where it earns its keep. On the master bus, a single instance with very low depth (1-2 dB of reduction) and a "Less Mud On The Master" style preset gives transparent polish.

## Typical settings ranges
- Lead vocal harshness (rap, R&B): 2-8 kHz, depth 3-6 dB reduction, soft mode, selectivity 5-7, sharpness 4-6, attack fast, release medium.
- Auto-Tune / pitch-correction artifacts: 4-9 kHz, depth 4-7 dB, sharpness 6-8 for narrow digital spikes, hard mode if aggressive.
- Distorted 808s / sub harmonics poking out: 150-400 Hz, sidechain from kick, depth 4-8 dB, low sharpness (2-4).
- Cymbal / trap hi-hat harshness: 5-12 kHz, soft mode, depth 3-5 dB, low selectivity for broad smoothing.
- Muddy low-mid buildup on synths/pads: 150-300 Hz, soft mode, depth 2-4 dB.
- Master bus polish: full-range, soft mode, 1-2 dB ceiling, high selectivity.

## Pro moves
- Use Delta mode (solo the removed signal) to confirm you are only catching harsh resonances, not vocal body or consonants. If you hear words, back off depth.
- Soft mode for transparent, transient-preserving work; Hard mode when the source is genuinely broken (cheap mic, over-processed sample).
- Sharpness is the Q control: high sharpness (7+) for narrow Auto-Tune zings and feedback rings; low sharpness (2-3) for broad tonal shaping.
- Selectivity is the threshold-of-prominence: high values touch only the loudest resonances (musical, dynamic); low values flatten everything in the band (heavier, more EQ-like).
- Mid/Side: process Mid only to tame center-panned vocal harshness without dulling stereo cymbals/reverb. Stereo link 100% for mono sources, 0% for hard-panned dual-mono.
- Sidechain a kick into the low band so 808 resonances duck only on the downbeat, leaving sustain intact between hits.
- Automate depth: pull harder on shouted ad-libs and hooks, ease off on intimate verses.

## Common mistakes
- Cranking depth past 8-10 dB on vocals: kills air, dulls consonants, makes the vocal sound gauzed-over.
- Treating it as a global EQ replacement: Soothe is for resonances, not tonal balance. Do your subtractive EQ first.
- Fast attack + fast release + high sharpness together: produces audible bitcrush/zipper artifacts.
- Skipping Delta listening: if you can sing along to the delta, you are cutting program material, not resonance.
- Stacking instances on every channel: CPU melts and the mix loses life. One well-placed instance beats five lazy ones.

## Engineer associations
Soothe2 became a near-default insert on modern pop, hip-hop, and R&B vocal chains after its 2020 release. It is widely associated with the Serban Ghenea / Manny Marroquin school of clean, radio-loud top end where vocals sit forward without ear fatigue. Modern trap and hyperpop mixers reach for it to tame harshness from distortion, Auto-Tune, and saturation plug-ins (Decapitator, Soundtoys Devil-Loc) in the 4-10 kHz range.

## Hip-hop / R&B applications
- Travis Scott-style stacked, distorted, Auto-Tuned vocals: 4-9 kHz, depth 5-7 dB, hard mode - tames the digital edge from heavy pitch correction without losing intentional grit.
- Distorted 808 with harsh upper harmonics: 200-600 Hz, depth 3-5 dB, soft mode - sub stays massive, mid-range stops fighting the snare.
- Trap hi-hat rolls (1/32 patterns): 6-12 kHz, depth 3-4 dB, low selectivity - glues the roll into smooth shimmer instead of a stabbing buzz.
- Female R&B lead, breathy top: narrow 6-9 kHz, sharpness 6-7, depth 3-5 dB - sibilance and air-spike controlled, breath texture survives.
- Master bus on a finished hip-hop mix: 1-2 dB max reduction, high selectivity - lifts perceived loudness ceiling before limiting without squashing transients.

## Sources
- https://oeksound.com/manuals/soothe2/ - official manual: depth, sharpness, selectivity, modes, bands, sidechain, delta.
- https://www.attackmagazine.com/technique/tutorials/adding-clarity-and-quality-with-oeksound-soothe2/ - Attack Magazine: 150-300 Hz mud, 6-12 kHz drum bus, master workflow.
- https://www.production-expert.com/production-expert-1/2020/6/24/taming-low-end-resonances-with-soothe2-from - Production Expert: low-end taming, sidechain from kick.
- https://www.edmprod.com/soothe-2/ - EDMProd: concrete depth examples and sharpness + fast attack/release artifact warning.
- https://mastering.com/soothe/ - Mastering.com: attack/release behavior, de-essing use cases.
