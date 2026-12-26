# Waves CLA-76

> Chris Lord-Alge's 1176 FET compressor — fast, aggressive, the rap vocal workhorse.

## What it does
CLA-tuned 1176 FET peak limiter emulation. Attack 20 us (fastest) to 800 us (slowest); release 50 ms to 1.1 s. Fixed ratios 4:1, 8:1, 12:1, 20:1, plus "All" (all-buttons-in / British mode). Two revisions: **Blacky** = Rev D/E "Blackface LN" (cleaner, lower noise, more transparent) and **Bluey** = Rev A/B "Silverface Bluestripe" (more midrange, more harmonic content, more aggressive). **Critical:** Attack and Release knobs are REVERSED — fully clockwise = fastest. Gain reduction is set by Input (no threshold); makeup by Output.

## Typical chain position
Insert, almost always the first compressor in a vocal chain — tames fast FET transients before a slower opto stage like CLA-2A handles the body. Drums: insert on snare/kick, or parallel bus on room mics / drum bus. Bass: after a tube/opto for character. Rarely the last compressor — its job is transient control, not gluing.

## Typical settings ranges
- **Vocals (rap lead):** Ratio 4:1, Attack ~3 (~400-500 us, preserves consonant snap), Release 7 (~50 ms), Input for 3-6 dB GR on loud syllables. CLA's starting point: Input 30, Output 18, Ratio 4:1, Attack 3, Release 7.
- **Drum bus / room mics:** Ratio "All", Attack fully clockwise, Release fully clockwise, drive for 10-20 dB GR — used parallel.
- **Snare:** Ratio 4:1 or 8:1, Attack 4-5 (lets stick through), Release faster than hit interval.
- **Bass / 808:** Ratio 4:1, slow attack (knob ~2), 2-4 dB GR. Avoid heavy GR on sub — FET sidechain pumps lows.
- **"All-buttons-in" mode:** ratio shifts to ~12-20:1 with non-linear curve, distortion increases, attack/release lag creates pumping overdrive.

## Pro moves
- **All-buttons-in parallel rap vocal:** duplicate vocal, slam an "All" CLA-76 (Input maxed, 15+ dB GR), blend ~20-30% under dry for aggression without losing intelligibility.
- **Blacky vs Bluey:** Blacky for transparent control on clean rap/R&B; Bluey when the vocal needs midrange grit (trap ad-libs, distorted hooks).
- **Slow-attack transient preservation:** Attack at 2-3 (~400-600 us) lets initial transients pass — keeps consonants and snare crack intact.
- **Serial with CLA-2A:** CLA-76 catches peaks (4-6 dB GR), CLA-2A does 2-4 dB slow opto leveling.
- **Dr. Pepper starting point:** Attack 10 o'clock, Release 2 o'clock, Ratio 4:1.
- **Drum room smash:** "All" mode on parallel room bus, 20 dB GR, blend for explosive ambience.

## Common mistakes
- **Misreading the knobs.** Fully clockwise is FASTEST. Attack at 7 = 20 us, destroyed transient.
- **Over-driving Input on a sub-heavy 808** — FET detector pumps lows; kick modulates bass.
- **Using "All" mode on lead vocals expecting transparency** — it's distortion, not clean compression.
- **Stacking CLA-76 after a brickwall limiter or another fast compressor** — no transient left to work on; you just add noise.
- **Wrong ratio:** 20:1 on a vocal sounds choked; 4:1 on a parallel drum smash sounds weak.

## Engineer associations
- **Chris Lord-Alge** — signature vocal chain built around this box (Green Day, Muse, Springsteen). Same settings: 4:1, Attack 3, Release 7.
- **Andrew Scheps** — 1176 on rap vocal bus (Jay-Z, Kanye), often in series with an LA-2A.
- **Tchad Blake** — "All" mode on drum room mics.
- **Manny Marroquin** — 1176 on rap leads (Kendrick, Post Malone), 6-8 dB GR.

## Hip-hop / R&B applications
- **Rap lead vocal:** CLA-76 (Blacky, 4:1, Attack 3, Release 7, 4-6 dB GR) -> CLA-2A (2-4 dB GR) -> subtractive EQ -> de-esser -> presence EQ.
- **Trap ad-libs / doubles:** CLA-76 Bluey "All" mode, slammed, mixed lower than lead — gritty distorted character behind the main.
- **R&B BGV stacks:** Blacky at 4:1, 2-3 dB GR per layer for even harmonies.
- **Parallel drum smash:** "All" mode on parallel drum bus, 15-20 dB GR, blended 20-40%.
- **808/sub bass:** Avoid heavy GR. If used, 4:1, slow attack, 1-2 dB GR — or use an opto/VCA instead.
- **Snare in trap:** 8:1, Attack 4, Release faster than hi-hat subdivision, 3-5 dB GR.

## Sources
- [Waves CLA-76 User Manual (PDF)](https://www.waves.com/1lib/pdf/plugins/cla-76-compressor-limiter.pdf) — official controls, ratio options, Blacky/Bluey revision descriptions.
- [UA 1176 Classic Limiter Collection Tips](https://www.uaudio.com/blogs/ua/1176-collection-tips) — "Dr. Pepper" starting point, all-buttons-in behavior, snare release advice.
- [Going to 11 — Tool Tips: 76'ing](https://www.goingto11.com/tool-tips-76ing/) — CLA's published vocal settings (Input 30, Output 18, 4:1, Attack 3, Release 7), reversed-knob explanation.
- [Sweetwater inSync — All-Button Mode](https://www.sweetwater.com/insync/all-button-mode/) — British mode mechanics, attack/release distortion behavior.
- [ARP Journal — All Buttons In: 1176 in Popular Music Production](https://www.arpjournal.com/asarpwp/all-buttons-in-an-investigation-into-the-use-of-the-1176-fet-compressor-in-popular-music-production/) — academic survey of 1176 use, attack 20-800 us spec, release 50-1100 ms spec.
