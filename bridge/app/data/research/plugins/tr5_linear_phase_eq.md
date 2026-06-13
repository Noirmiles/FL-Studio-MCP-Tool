# IK Multimedia T-RackS Linear Phase EQ

> Transparent 6-band FIR equalizer for surgical mastering moves and phase-critical mults.

## What it does
A 6-band FIR (finite impulse response) parametric EQ in the T-RackS 5 mastering suite. Every band can be configured as HP, low shelf, peaking, high shelf, or LP. Because it is linear phase, the filter introduces zero phase shift across the spectrum — boosts and cuts do not smear the time relationship between frequencies, so multi-mic sources, duplicated mults, and full mixes stay phase-coherent. Sonically it is clean and almost characterless — not a "tone" EQ. The tradeoffs are constant processing latency (PDC-compensated by FL Studio) and pre-ringing: a faint pre-echo before transients that gets worse with higher gain, higher Q, and steeper slopes.

## Typical chain position
Mastering: insert on the master bus, usually after a glue compressor (post-comp) so the EQ shapes the compressed balance rather than feeding non-uniform energy into the compressor. Mix bus: drum bus insert for surgical cuts. Stem/parallel: any time you split a source into duplicates (parallel comp, low/high splits, multi-mic drums), put linear phase on each branch so the recombination stays coherent. Avoid on tracking, individual drum hits, or any solo transient source where pre-ring will dull the attack.

## Typical settings ranges
- HP filter: 20-35 Hz on master, 6-12 dB/oct, gentle slopes only — steep HPFs pre-ring badly.
- Low-mid mud cut: 200-400 Hz, -1.5 to -3 dB, Q 1.0-1.8.
- Upper-mid honk/box cut: 500-900 Hz, -1 to -2.5 dB, Q 1.5-3.0.
- Presence shelf: 3-6 kHz, +0.5 to +1.5 dB, wide Q (0.7-1.0).
- Air shelf: 12-16 kHz, +0.5 to +2 dB, broad.
- Surgical notches (resonances): Q 6-10, cut up to -6 dB.
- Latency: roughly 40-90 ms at 44.1/48 kHz depending on quality mode — fine for mixing/mastering, unusable for live monitoring.

## Pro moves
- Pair with a minimum-phase EQ (e.g., T-RackS EQ PB, Pro-Q) in the same chain: linear phase for cuts, minimum phase for tonal/colored boosts.
- M/S mastering: cut 200-400 Hz on the Side channel by -1 to -2 dB to tighten the low end, then a wide +1 dB shelf at 10 kHz on Side for air without phase-induced width collapse.
- Parallel low-end split: HP a copy of the mix at 120 Hz with linear phase, compress hard, sum back. Phase coherence keeps the kick from comb-filtering when recombined.
- Drum bus: notch room resonances (e.g., 230 Hz, Q 8) without rotating the snare/kick phase against the overheads.
- Use the broadest Q you can get away with — wider Q = less pre-ring. If you need a tight notch, accept that minimum phase will sound punchier on transient sources.
- Reference A/B with PDC off briefly to feel how much latency you are committing.

## Common mistakes
- Slapping it on a solo kick or snare and wondering why the attack feels softer — that is pre-ringing eating the transient.
- Steep HPF at 60-100 Hz on hip-hop master to "clean sub" — pre-ring smears the 808 attack. Use 20-30 Hz gentle, or do the HPF with a minimum-phase EQ.
- Large boosts (>4 dB) with high Q — biggest pre-ring offender.
- Using it for tone/character — it has none; reach for a Pultec-style instead.
- Tracking or monitoring through it: latency makes performers play behind the beat.

## Engineer associations
Mastering-leaning users in the IK ecosystem; conceptually aligned with how Bob Katz, Bob Ludwig, and Ian Shepherd describe using linear phase for surgical mastering cuts. Mike Senior (Mixing Secrets) recommends linear phase specifically for parallel/multing scenarios and multi-mic drum buses. Hip-hop mastering engineers like Colin Leonard and Dave Kutch reach for linear phase on broad master-bus tonal moves while keeping minimum-phase EQs for character.

## Hip-hop / R&B applications
- 808/trap master: gentle 20 Hz HPF 6 dB/oct, -2 dB at 280 Hz Q 1.2 to clear vocal pocket, +1 dB shelf at 12 kHz for hat air. Keep 60-120 Hz untouched here — use minimum-phase EQ for sub shaping.
- R&B vocal bus (parallel chain): duplicate vocal, linear-phase HP at 200 Hz on the bright copy, compress, blend. Phase coherence preserves the lead's body when recombined.
- Drum bus de-mud: -2.5 dB at 320 Hz Q 1.5 across kick+snare+hats group without smearing snare transient against overheads.
- M/S width on R&B mix: -1.5 dB at 250 Hz on Side, +1 dB at 8 kHz on Side — opens the stereo image without phase artifacts collapsing mono compatibility.

## Sources
- https://www.ikmultimedia.com/products/trlinphaseeq/ — IK Multimedia official product page (6 bands, filter types, surgical/broad Q use cases).
- https://www.sonarworks.com/blog/learn/should-you-be-using-linear-phase-eq — When linear phase wins: narrow cuts, parallel processing, multi-mic blends; pre-ringing tradeoff.
- https://reverb.com/news/linear-phase-vs-regular-eq-which-is-better — Linear vs minimum phase comparison and mastering use cases.
- https://mastering.com/linear-phase-eq/ — Dos/don'ts for linear phase in mastering, pre-ring punch loss warning, CPU cost.
- https://en.audiofanzine.com/software-parametric-eq/ik-multimedia/t-racks-linear-phase-eq/user_reviews/ — End-user reports on transparency and CPU load in highest-quality mode.
