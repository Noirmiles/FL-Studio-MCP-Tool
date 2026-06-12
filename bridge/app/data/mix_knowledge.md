# Hip-Hop / R&B Mix Knowledge Primer

Reference for mixing decisions in FL Studio with Waves Ultimate, Plugin Alliance, and FabFilter libraries. All values are starting points; adjust by ear within the stated ranges.

## Mix philosophy

**Mike Dean (Kanye, Travis Scott, Pop Smoke)** — Prioritizes saturated low-mids, analog-modeled distortion across every bus, and aggressive 808 presence. Reaches for tape emulations (Decapitator, Kramer Tape), heavy bus compression (SSL G), and parallel distortion on drums. Vocals get analog warmth and tube saturation rather than surgical EQ. Master bus runs hot into a soft clipper. Mids carry weight; high end stays smooth and rolled. Width comes from saturation harmonics, not stereo wideners. Expect 808s pushed +2 to +4 dB hotter than industry average.

**Bruce Swedien (Michael Jackson, Quincy Jones era)** — Drums recorded and mixed with physical depth as the first priority. Layered kick samples for body plus attack, snare sample plus room, tight gating. Strong use of acoustic space: short room reverb on drums (0.4-0.8s), longer plate on vocals (2-3s). Believed mono compatibility was non-negotiable. Every sound has its own frequency window via subtractive EQ first. No two elements compete in the same band. Width is earned through arrangement, not stereo plugins.

**Mixed By Ali (Kendrick, TDE)** — Vocal-forward, hyper-detailed. Lead vocal sits 3-5 dB above modern average. Multiple stages of light compression (CLA-2A into 1176-style) totaling 6-9 dB. Heavy de-essing in two narrow bands. Doubles panned hard 90-100% L/R, lower 6-8 dB. Ad-libs filtered, drenched in plates or 1/4 dotted delays. Drums sit below vocals always. Reverbs are short and tasteful, never washy. Low end disciplined; sub locked mono below 100 Hz.

**Quincy Jones (production-feeds-mixing principle)** — "Leave space at the recording stage." Arrangement decisions resolve 70% of mix problems. If two elements clash at 300 Hz, the fix is at the source: re-pitch, re-voice, mute one. Mixing is the final 30%. The LLM should always ask: can this be fixed by arrangement (mute, gain ride, retiming) before reaching for a plugin? Frequency overlap is composition's problem, not EQ's problem.

## Vocal chain templates

### Lead vocal (modern rap / R&B)
1. Gain stage to -18 dBFS RMS at input
2. Subtractive EQ (Pro-Q 3) — high-pass 80 Hz 24 dB/oct; narrow cut -3 to -5 dB at 250 Hz (boxy); narrow cut -2 to -4 dB at 400 Hz (mud); narrow cut -2 to -3 dB at 4.5 kHz (harsh)
3. Compression #1 fast (CLA-76 or 1176-style) — ratio 4:1, attack 5 ms, release 50 ms, 3-6 dB gain reduction, peak control
4. Compression #2 slow (CLA-2A) — ratio 2:1, attack 20 ms, release auto, 2-3 dB gain reduction, level smoothing
5. De-essing (soothe2 or Sibilance) — narrow band 6-9 kHz, threshold for 3-5 dB reduction on sibilants
6. Dynamic resonance control (soothe2) — full band, light depth 30-40%, catches hot resonances
7. Additive EQ — +1 to +2 dB shelf at 10-12 kHz (air); +1 dB bell at 2.5-3 kHz Q 1.0 (presence)
8. Saturation (Decapitator type A or E) — drive 1-2 dB, mix 30-50%, even-harmonic warmth
9. Reverb send — plate (Valhalla VintageVerb plate mode), 1.8-2.2s decay, pre-delay 40-60 ms, high-cut 8 kHz, low-cut 300 Hz
10. Delay send — 1/8 dotted, feedback 25-35%, low-pass 5 kHz, ping-pong width 60%

### Doubles
1. High-pass 120 Hz (more aggressive than lead)
2. Pro-Q 3 — match lead's subtractive moves; cut -4 dB at 2-3 kHz to leave room for lead
3. CLA-2A or LA-2A — 3-4 dB gain reduction
4. Pan hard 90-100% L and R
5. Level: -6 to -9 dB below lead
6. Low-pass 10 kHz so they don't compete in the air band
7. Same reverb send as lead (smaller amount); skip delay sends

### Ad-libs
1. High-pass 150 Hz
2. Telephone EQ option — band-pass 400 Hz to 4 kHz for character ad-libs
3. Heavy compression — 6-10 dB gain reduction, ratio 6:1
4. Pitch shifter for "deep" ad-libs (-4 to -7 semitones) or "high" (+5 to +7 semitones)
5. Heavy plate reverb send — 30-50% wet, 2.5-3.5s decay
6. 1/4 dotted delay — feedback 35-50%, low-pass 3 kHz
7. Pan: variable per ad-lib — 30L, 30R, center, hard L/R
8. Level: -8 to -12 dB below lead

### Hook vocal
1. Same subtractive chain as lead
2. Compression slightly heavier — 5-8 dB total gain reduction
3. Additive EQ pushed: +2-3 dB at 10-12 kHz, +1.5 dB at 3 kHz
4. Saturation pushed: 2-3 dB drive, 50-60% mix
5. Stack 3-5 layers: lead center, 2 octave-up wide, 2 unison wide
6. Bus all hook vocals; SSL bus comp 2:1, 2 dB GR
7. Longer reverb than verse — 2.5-3s plate, pre-delay 60-80 ms
8. Hook level: +1 to +2 dB above verse lead

### Rap verse
1. Subtractive EQ as lead; extra cut at 200-300 Hz for chesty male rappers
2. Compression #1 fast — 1176 4:1 or all-buttons mode, 4-7 dB GR
3. Compression #2 slow — CLA-2A 2-3 dB
4. Clipper or saturator before peak limiting (StandardCLIP, Decapitator) — catch transients without pumping
5. De-ess narrow 6-8 kHz
6. Less reverb than R&B lead — 1.2-1.8s plate, pre-delay 30-40 ms, send -15 dB
7. Slap delay 80-120 ms, single repeat, low-pass 4 kHz, 10-15% wet
8. Optional: 1/8 dotted delay on tail of bars only via clip automation

## Drum philosophy

### Kick + 808 relationship
- Kick occupies 60-100 Hz for body; 2-5 kHz for click
- 808 occupies 30-60 Hz for sub fundamental; 80-150 Hz for character
- High-pass kick at 30-40 Hz to clear sub for 808
- Notch kick at 808's fundamental note (if 808 is A1 = 55 Hz, notch kick -3 dB at 55 Hz)
- Sidechain 808 to kick — fast attack 0.1-1 ms, release 80-120 ms, 4-8 dB ducking
- Mono everything below 100 Hz (Pro-Q 3 mid-side mode or bx_solo)
- Saturate 808 in 100-300 Hz range to add harmonics that survive on phone speakers
- Layer 808 with a sine sub for fundamental + a distorted layer for harmonics

### Snare layering
- Body layer: acoustic snare sample, fundamental 180-220 Hz
- Crack layer: clap or top-snare sample, presence 3-6 kHz
- Room layer: room reverb or sampled room snare, low level -12 dB
- EQ body: cut 400-600 Hz boxiness; boost 200 Hz body +2 dB
- EQ crack: high-pass 200 Hz; boost 5 kHz +3 dB
- Bus all snare layers; compress with API-style or 1176, 3-5 dB GR, fast attack
- Transient designer (Smack Attack, Transient Shaper) — +3 to +6 dB attack
- Pitch tune snare layers to song key (often root or 5th)

### Hi-hats
- High-pass 300-500 Hz (closed hats), 250 Hz (open hats)
- Cut 1-2 kHz -2 dB to clear vocal space
- Boost 8-12 kHz +2 dB for air
- Tame harshness 5-7 kHz with soothe2 or dynamic EQ
- Level: -12 to -15 dB below kick
- Width: pan main hat 10-20% off-center; stereo width on open hats only
- Compress lightly — 2 dB GR with slow attack to preserve transients

### Drum bus glue
- bx_glue or SSL G-Master bus compressor
- Ratio 2:1 or 4:1, attack 10-30 ms, release auto or 100 ms
- 2-3 dB gain reduction max
- Saturation after compression: Decapitator type A, 1-1.5 dB drive
- Optional gentle EQ: +1 dB at 80 Hz, +1 dB at 10 kHz on bus
- Soft clip the drum bus for +1-2 dB extra loudness without peaks

### Parallel compression
- Send drums to aux bus; compress aux heavily
- 1176 all-buttons, 10-15 dB GR, fastest attack and release
- Blend 20-40% with dry
- High-pass parallel bus at 100 Hz to avoid sub pump
- Snare and kick benefit most; cymbals less

## Low-end management

### The sub-808-kick triangle
- Sub-bass (synth or 808 sub layer): 30-60 Hz
- 808 mid-body: 60-120 Hz
- Kick: 60-100 Hz fundamental, 2-5 kHz click
- Only ONE element can dominate any given band
- If song uses sub bass and 808 separately, choose: 808 carries 30-60 Hz OR sub does (not both)
- High-pass kick at 35-50 Hz when 808 is the sub
- High-pass 808 at 30 Hz to remove inaudible rumble (saves headroom)

### Mono compatibility
- Everything below 100 Hz must be mono
- Use Pro-Q 3 stereo placement set to mono below 120 Hz
- Test mix in mono (bx_solo) — sub should not disappear
- Stereo bass is a phase trap; mono it always for streaming and clubs

### Sidechain ducking (low end)
- Kick triggers 808 sidechain compressor
- Attack: 0.1-1 ms (catch the kick instantly)
- Release: 60-120 ms (recover before next kick)
- Ratio: 4:1 to 8:1
- Threshold: 4-8 dB gain reduction on the 808
- Use LFOTool or Kickstart for rhythmic visual ducking when sidechain compressor sounds unmusical
- Light ducking on bass guitar / bass synth: 2-3 dB only

### Reference loudness for low end
- Sub fundamental should peak -6 to -3 dB below mix peak
- Low end (20-100 Hz) measured on RTA should sit around -10 to -6 dB relative to 1 kHz reference
- 808 RMS in solo: -8 to -6 dBFS
- Kick peak in solo: -6 dBFS after processing

## Master bus chain templates

### Clean / transparent (FabFilter family)
1. Pro-Q 3 — gentle corrective EQ, 0.5-1 dB moves only
2. Pro-MB — multi-band catch on problem frequencies, 1-2 dB GR
3. Pro-L 2 — true peak limiter, -1 dBTP ceiling, 2-4 dB GR
Surgical and uncolored. Use when the mix is already saturated and only needs level control. Best for jazz-leaning R&B or detailed productions.

### Glued / SSL-style (bx_glue, SSL G-Master, Waves CLA)
1. bx_glue or SSL G-Master Buss — 2:1 ratio, 30 ms attack, auto release, 1-2 dB GR
2. CLA-2A or Pultec-style EQ — +0.5 dB low shelf 60 Hz, +0.5 dB high shelf 12 kHz
3. Pro-L 2 — modern setting, 2-3 dB GR
Cohesion and weight. Use when mix elements feel disconnected. Adds analog stickiness.

### Saturated / warm (Decapitator, Soundtoys, vintage emulations)
1. Decapitator type A — 1-2 dB drive, mix 50%
2. Kramer Master Tape or J37 — tape saturation, low bias
3. Pultec EQP-1A — +1 dB at 60 Hz boost AND cut trick; +1 dB at 12 kHz
4. Pro-L 2 — transparent mode, 3-4 dB GR
Analog character, harmonic richness. Use for Mike Dean style or vintage-leaning hip-hop.

### Modern / loud (Ozone, Pro-L 2, OTT-style)
1. Ozone Equalizer — surgical cuts, dynamic EQ on 250 Hz and 5 kHz
2. Ozone Dynamics multi-band — 4 bands, 1-2 dB GR each
3. Ozone Exciter — light tape mode on highs only
4. Ozone Imager — widen 8-16 kHz only, never below 200 Hz
5. Pro-L 2 — aggressive mode, 4-6 dB GR, -0.3 dBTP
Competitive streaming loudness. Use when target is -8 to -10 LUFS short-term.

## Common problems to fix mappings

- "Vocals sound boxy" → high-pass 80-120 Hz; narrow cut -3 to -5 dB at 250-400 Hz with Pro-Q 3
- "Vocals sound harsh" → de-ess narrow band 6-9 kHz with Sibilance or soothe2; dynamic cut -2 to -4 dB at 3-5 kHz
- "Vocals sound muddy" → cut -2 to -3 dB at 200-300 Hz; check overlap with snare body
- "Vocals lack presence / sit behind beat" → boost +1 to +2 dB at 2.5-3 kHz Q 1.0; reduce reverb send by 3 dB; check drum bus is not eating 2-4 kHz
- "Vocals lack air" → boost +1 to +2 dB shelf at 10-12 kHz; check de-esser is not over-attenuating air
- "Vocals sound nasal" → cut -2 to -3 dB at 800 Hz - 1 kHz
- "Vocals sibilant after de-essing" → de-ess in two stages: 5-7 kHz and 7-9 kHz separately; or use multi-band 6-10 kHz
- "Drums sound dull" → boost +2 to +3 dB at 3-5 kHz on snare/hats; transient designer +3 dB attack; saturation on drum bus
- "Drums lack punch" → transient designer on kick and snare; parallel compression at 1176 all-buttons 20% blend; check attack times on bus comp (slower attack preserves transients)
- "Kick lacks weight" → boost +2 dB at 60-80 Hz; saturate 100-200 Hz; sidechain bass elements out of kick path
- "808 sounds thin on phone" → saturate at 150-300 Hz harmonics layer; add distorted parallel layer
- "808 distorts in club" → high-pass at 30 Hz; check phase relationship with kick; tune 808 to song key
- "Mix sounds muddy" → subtractive EQ sweep 200-400 Hz on every track; check 808-kick clash; high-pass non-bass elements at 100-200 Hz
- "Mix sounds thin" → check phase issues; verify mono compatibility; add saturation to low-mids 200-500 Hz on drums and bass
- "No punch overall" → kick and snare transient enhancement; drum bus parallel comp; check master bus attack time (too fast kills punch)
- "No width" → mid-side EQ to widen 4-12 kHz; stereo widener on hats and keys ONLY; never widen below 200 Hz; check reverbs are stereo
- "Mix too narrow" → pan instruments more aggressively; double-track guitars; stereo chorus on synths; widen reverb return
- "Loud at -14 LUFS but lacks energy" → multi-band compression to control dynamics; saturation on every bus; master bus glue compression; consider clipping before limiting
- "Vocals don't sit in the mix" → duck reverb/delay sends -3 to -6 dB on vocal hits; slot vocal at 1-3 kHz with subtractive cuts on competing elements; sidechain instrumental bus -1 dB to vocal
- "Snare gets lost" → boost +3 dB at 200 Hz (body) and 5 kHz (crack); side-chain hats/perc slightly to snare; bring snare reverb forward
- "Hi-hats too loud / piercing" → cut -2 to -3 dB at 6-8 kHz; soothe2 to tame resonances; lower level 2-3 dB
- "Mix collapses on phone speaker" → check low-mid (200-500 Hz) energy; add saturation harmonics to bass; check vocal presence at 2-4 kHz
- "Reverb sounds washy / unclear" → reduce decay time 20-30%; high-pass reverb return at 300 Hz; low-pass at 8 kHz; add pre-delay 40-80 ms; sidechain reverb to dry vocal
- "Bass disappears in car" → check mono compatibility; saturate harmonics 100-300 Hz; verify sub is not phase-canceling with kick
- "Limiter pumping on master" → reduce gain reduction to under 4 dB; switch to slower release; add clipper or saturator before limiter to handle transients
- "Mix sounds dated / amateur" → reference modern releases; check vocal level (likely too low); check drum saturation (likely too clean); push master loudness
- "Vocal sounds dry / unfinished" → add plate reverb send (-12 to -18 dB return); add 1/8 dotted delay at 15-25% wet; light chorus on doubles only
- "Vocal sounds over-processed / robotic" → reduce compression ratios; remove one stage of compression; reduce de-esser depth; bypass tuner or reduce retune speed
- "Mix loses energy in chorus" → automate +1 dB vocal, +1 dB drums, +2 dB reverb send into chorus; add hi-hat layer or open hat on downbeats; widen synth pads
- "Beat sounds empty under verse" → leave it; verses should have less; if truly empty add filtered hat layer or subtle pad
- "Stereo image collapses to center" → check sum-to-mono on every channel; widen instruments not vocals; pan kick/snare/bass dead center; pan everything else
- "Master sounds harsh after limiting" → reduce gain reduction; add Pultec EQ +0.5 dB at 12 kHz before limiter; switch limiter mode to softer (Pro-L 2 modern or smooth)
- "Low-end pumps too much under kick" → reduce sidechain ratio; lengthen release; check if multiple compressors are stacking sidechain
- "808 sounds different on every speaker" → check fundamental note alignment with kick; saturate 100-300 Hz so harmonics carry; ensure mono below 100 Hz

## Sidechain conventions

- Kick to 808 — heavy duck, 4-8 dB GR, attack 0.1-1 ms, release 80-120 ms, ratio 4:1 to 8:1
- Kick to bass guitar / synth bass — lighter, 2-4 dB GR, attack 1-5 ms, release 100-150 ms
- Kick to pads / keys — pumping effect for groove, 3-6 dB GR, slower release 200-400 ms for visible pump
- Lead vocal to reverb return — 3-6 dB GR, attack 5-10 ms, release 100-200 ms; reverb ducks during dry vocal
- Lead vocal to delay return — same as reverb but lighter, 2-4 dB GR
- Lead vocal to instrumental bus — 1-2 dB GR, fast attack, slow release; carves vocal space
- Hi-hats to low end — rare aesthetic effect for trap; 2-3 dB GR
- Snare to reverb tail — gates reverb cleanly between hits
- Compressor pitfalls: attack too slow lets transients through (defeats sidechain); release too fast causes audible pumping; release too slow muddies groove
- Use LFOTool or Kickstart for rhythmic ducking when you need consistent shape; use compressor sidechain when you want dynamic response to hit velocity

## Reference loudness targets

- Streaming standard: -14 LUFS integrated (Spotify, Apple Music, YouTube normalize to this)
- Modern hip-hop master loudness: -9 to -11 LUFS integrated; -7 to -8 LUFS short-term
- R&B master loudness: -10 to -12 LUFS integrated for dynamic productions
- True peak ceiling: -1 dBTP for safety on streaming codecs; -0.3 dBTP minimum on aggressive masters
- Crest factor for hip-hop: 8-11 dB (peak to RMS); below 7 dB is over-limited and lifeless
- Dynamic range (DR): 6-9 for modern hip-hop is typical; below 5 is crushed
- Stem loudness pre-master: aim for -6 dBFS peak on master, -18 dBFS RMS, so mastering has headroom
- Vocal LUFS in mix: lead vocal should measure 2-4 LU above instrumental
- LLM warnings: warn if user pushes past -8 LUFS integrated (distortion risk); warn if dynamic range under 5 (lifeless); warn if true peak above -0.1 dBTP (intersample peaks clip codecs)
- Reference tracks: A/B with a recent commercial release at matched LUFS; never compare unmatched

## EQ frequency map

- 20-40 Hz: sub-sub; usually high-passed unless club music; felt not heard
- 40-60 Hz: sub fundamental; 808 sub; risk of mud on small speakers
- 60-120 Hz: kick body, bass fundamental, 808 character; weight zone
- 120-200 Hz: warmth, chest, snare body fundamental; mud risk if buildup
- 200-300 Hz: warmth in vocals/guitars; biggest mud risk in hip-hop mixes
- 300-500 Hz: boxiness risk in vocals and drums; "honk" zone
- 500-800 Hz: body of midrange instruments; "cardboard" zone if overemphasized
- 800-1.5 kHz: nasal zone in vocals; intelligibility of midrange
- 1.5-3 kHz: vocal intelligibility, presence, "bite" on snare and guitars
- 3-5 kHz: attack, edge, vocal clarity; harshness risk if pushed
- 5-7 kHz: sibilance ("s" sounds); de-ess zone
- 7-10 kHz: brightness, breath in vocals, cymbal shimmer
- 10-14 kHz: air, openness, sparkle
- 14-20 kHz: ultra-air; mostly felt; harshness risk on cheap converters

## When to use specific tools

### Dynamic EQ vs static EQ
- Static EQ (Pro-Q 3 standard mode) — constant tonal shaping; corrective cuts that should always be there
- Dynamic EQ (Pro-Q 3 dynamic bands, F6, TDR Nova) — frequency-dependent compression; only attenuates when the frequency exceeds threshold; use for sibilance, resonances that ring on certain notes, snare 400 Hz that builds up only on hard hits

### Single-band vs multi-band compression
- Single-band (CLA-76, CLA-2A, 1176, LA-2A) — level control on a complete signal; use on vocals, drums, individual instruments
- Multi-band (Pro-MB, C6, Ozone Dynamics) — independent control per frequency band; use on mix bus, master, or stems where different frequency ranges need different treatment; tame boomy low end without affecting top

### Mastering limiter vs clipper
- Limiter (Pro-L 2, L2, Ozone Maximizer) — transparent peak control; use for final ceiling; lookahead prevents overshoot
- Clipper (StandardCLIP, Kazrog KClip, GClip) — distorts peaks instead of limiting; preserves perceived punch; use BEFORE limiter to shave transients so limiter does less work; 1-3 dB of clipping is invisible on drums

### Linear-phase vs minimum-phase EQ
- Minimum-phase (Pro-Q 3 default, all analog-modeled EQs) — natural sound; low latency; small phase shift at cut/boost frequencies
- Linear-phase (Pro-Q 3 linear mode, Ozone EQ linear) — zero phase shift; pre-ringing artifact on transients; use on master bus, parallel processing, or where phase coherence matters (mid-side processing, surgical work on drums)

### Algorithmic vs convolution reverb
- Algorithmic (Valhalla VintageVerb, Pro-R, Lexicon) — flexible parameters; CPU light; better for vocals and synths; modulated tails
- Convolution (Altiverb, IR-1, Waves IR-L) — captured real spaces; realistic; CPU heavy; better for drum rooms and acoustic spaces
- Hip-hop default: algorithmic plate on vocals; small algorithmic room on drums

### Tape vs tube saturation
- Tape saturation (Kramer Tape, J37, Decapitator type E) — soft high-end roll-off; compression of transients; cohesion; use on drum bus, master, individual sources for analog cohesion
- Tube saturation (Decapitator type A, FabFilter Saturn tube models) — even-order harmonics; warmth; use on vocals, bass, leads for harmonic richness
- Transformer / console saturation (bx_console, Scheps Omni Channel) — subtle thickening; use on every track for analog feel
- Diode / transistor distortion (Decapitator type N or P, Devil-Loc) — aggressive; use sparingly on snare, vocal effects, parallel buses

### soothe2 specific
- Use on vocals to tame dynamic resonances (replaces multiple dynamic EQ cuts)
- Use on cymbals to tame harsh peaks
- Depth 30-60% is usually transparent; over 70% sounds processed
- Soft mode for natural tone; hard mode for aggressive sources

### Pro-Q 3 specific
- Use dynamic bands instead of separate dynamic EQ plugin
- Use mid/side mode to widen highs only (above 4 kHz)
- Use brick-wall high-pass below 30 Hz on every non-bass track
- EQ match feature: match commercial reference's tonal balance to your mix
