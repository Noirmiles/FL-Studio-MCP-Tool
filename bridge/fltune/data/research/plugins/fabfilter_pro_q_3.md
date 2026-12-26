# FabFilter Pro-Q 3

> Transparent surgical EQ with dynamic bands, mid/side, and spectrum-grab workflow.

## What it does
Pro-Q 3 is a 24-band parametric EQ with selectable Zero Latency, Natural Phase, and Linear Phase modes, per-band Left/Right or Mid/Side routing, and per-band dynamic operation (each band can act like a mini multiband compressor/expander around its frequency). Its signature is "no signature" — it is intentionally clean and uncolored, which makes it the default precision tool in modern in-the-box hip-hop and R&B mixing. The real-time analyzer plus Spectrum Grab (hover the analyzer to lock onto a peak and drag a band onto it) turn problem-finding into a one-gesture move.

## Typical chain position
First insert on most channels as a corrective HPF/clean-up stage before compression. A second instance lands post-comp for tonal shaping (presence, air, mud) once the dynamics are settled. On the master bus it works in Linear Phase at High resolution for transparent broad tilts; dynamic bands are still available up to High (Very High / Maximum disable dynamic mode).

## Typical settings ranges
- Rap vocal HPF: 80-100 Hz, 24 or 48 dB/oct (push to 100-120 Hz for higher male voices, lower for baritones)
- Mud/boxiness cut: -2 to -4 dB at 200-400 Hz, Q 1.0-1.5
- Nasal/honk cut: -1 to -2 dB around 800 Hz-1 kHz, Q 2-4
- Presence boost: +2 to +4 dB at 2-5 kHz, Q 0.7-1.2
- Air shelf: +2 to +3 dB high shelf at 10-16 kHz
- De-ess (dynamic band): narrow bell, Q 4-8, sibilance band 5-9 kHz, threshold ~-30 dB, range -3 to -6 dB
- 808/kick separation: dynamic cut at 60-80 Hz on the 808 sidechained from the kick, range -3 to -5 dB
- Hi-hat tame: dynamic bell 6-10 kHz, range -2 to -4 dB
- Master tilt: low shelf +0.5 to +1 dB at 80 Hz, high shelf +0.5 to +1.5 dB at 12 kHz, Linear Phase

## Pro moves
- Spectrum Grab: hover the analyzer, let it freeze, drag the highlighted yellow peak dot down to instantly create a band on the offender (great for finding 250 Hz boxiness or 3 kHz harshness on takes).
- Dynamic bell for de-essing instead of a dedicated de-esser - narrower, more musical, and only triggers when sibilance actually crosses threshold (auto-threshold = max position).
- Mid/Side moves: cut sides at 200-300 Hz to tighten low-mids without thinning the lead vocal; boost sides at 10-12 kHz for stereo air on a master without brightening center vocal.
- External sidechain trigger: route the kick to Pro-Q 3 on the 808 bus and use a dynamic cut at 50-80 Hz so the 808 dips only when the kick hits.
- EQ Match: capture the spectrum of a reference vocal and let Pro-Q 3 suggest a curve - useful for matching ADR-style punch-ins or aligning a feature verse to the host.
- Per-band solo: alt-drag a band to audition exactly what frequency you're grabbing before committing the move.

## Common mistakes
- Leaving the analyzer's visual peaks as the decision-maker - the analyzer shows energy, not what's actually offensive; always confirm by ear with band solo.
- Stacking subtractive boosts above 2 kHz with high Q and creating a phasey, brittle vocal; use wider Q (0.7-1.2) for tonal shaping moves.
- Using Linear Phase on transient sources (kick, snare) - pre-ringing smears the attack. Use Zero Latency or Natural Phase on drums.
- Forgetting to disable dynamic mode when bouncing in Very High / Maximum resolution - dynamic bands silently stop processing.
- HPF at 24 dB/oct set too high (150 Hz+) on male rap vocals - thins the chest and loses weight that the 808 doesn't actually cover.

## Engineer associations
Andrew Scheps (Jay-Z, Adele) uses Pro-Q for surgical work inside an otherwise analog-modeled chain. Mike Dean cites FabFilter EQs in his Travis Scott / Kanye sessions. Dave Pensado and Jaycen Joshua have featured Pro-Q 3 on Pensado's Place breakdowns as the go-to for transparent corrective EQ. It is also a default reference plugin in Mike Senior's Mixing Secrets for the Small Studio teaching materials for "clean EQ" examples.

## Hip-hop / R&B applications
- Rap lead vocal: HPF 90 Hz/24 dB-oct -> -3 dB at 300 Hz (Q 1.2) for mud -> -2 dB dynamic at 2.8 kHz for harsh consonants -> +3 dB at 4 kHz (Q 1.0) for presence -> +2 dB shelf at 12 kHz for air. Place pre-comp for HPF/mud, post-comp for presence/air.
- R&B lead vocal: gentler HPF at 70-80 Hz, mid/side boost +1 dB at 8 kHz on sides for breath/silk, dynamic -3 dB at 6.5 kHz for sibilance.
- 808: HPF off (or 20 Hz safety), dynamic -4 dB at 60 Hz sidechained from kick, -2 dB at 250 Hz to clear vocal lows, +1 dB at 80 Hz for sub weight.
- Hi-hats / trap loops: HPF 250-400 Hz, dynamic -3 dB at 8 kHz to stop ear fatigue on rolls, -2 dB at 3 kHz for plastic-ness.
- Background vox stack: mid/side - cut mids -3 dB at 1-3 kHz to clear the lead, boost sides +2 dB at 10 kHz for width.
- Master bus: Linear Phase, +0.7 dB shelf at 60 Hz, -0.5 dB at 350 Hz, +1 dB shelf at 14 kHz.

## Sources
- https://www.fabfilter.com/help/ffproq3-manual.pdf - Official Pro-Q 3 manual (filter shapes, slopes, dynamic EQ behavior).
- https://www.fabfilter.com/help/pro-q/using/dynamic-eq - Dynamic EQ auto-threshold, attack/release behavior, Linear Phase limitations.
- https://theproaudiofiles.com/4-applications-for-the-fabfilter-pro-q-3/ - Pro Audio Files: mid/side mastering moves and dynamic EQ for conflict resolution.
- https://www.producerspot.com/mixing-and-mastering-tips-fabfilter-pro-q3/ - Mid/side and dynamic EQ techniques for vocals and busses.
- https://www.musicguymixing.com/eq-hip-hop-vocals/ - Hip-hop vocal EQ targets (HPF 80-120 Hz, 200-400 Hz mud, 2-5 kHz presence, 10-16 kHz air).
- https://rysupaudio.com/blogs/news/how-to-mix-hip-hop-vocals - Rap vocal chain context, 808/vocal low-end conflict management.
