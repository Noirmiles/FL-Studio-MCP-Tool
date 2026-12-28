# Modern Hip-Hop / R&B Mix Engineering Reference

Compiled 2026-06-11. Cross-checked across multiple sources; primary-source-grade where 2+ sources corroborate.

---

## 1. Vocal Mixing

### 1a. Lead vocal chain order
Standard pro chain is **subtractive-first, additive-last**:

`Gain stage → Subtractive EQ (HPF + mud cut) → De-esser → Compressor 1 (fast/peaks) → Compressor 2 (slow/leveling) → Additive EQ (presence/air) → Saturation → FX sends (delay/reverb)`

The de-esser sits **before the main compressor** so the compressor doesn't pump on sibilance and exaggerate it. Additive EQ goes **after** dynamics so the compressor doesn't fight the boosts you just added. Many engineers (1176 + LA-2A-style stack) split compression into **two stages**: 1176-style at 4:1 or 8:1 catching peaks (3–10 dB GR), then a slower opto/VCA at 2:1 doing 1–3 dB of "leveling glue."

### 1b. Standard rap-vocal EQ moves
- **HPF**: 80–120 Hz (deeper voices 60–80 Hz). Never higher than ~150 Hz on lead.
- **Mud cut**: −2 to −4 dB narrow at 250–400 Hz.
- **Boxiness**: optional −1 to −2 dB around 500–800 Hz.
- **Presence/clarity**: +2 to +4 dB shelf or wide bell at 3–6 kHz (this is where rap "cuts").
- **Air**: +1 to +3 dB shelf at 10–15 kHz. Modern style: keep air **moderate**, lean on the presence band instead.

### 1c. Auto-Tune / Waves Tune
Retune-speed bands:
- **0–5** — hard, robotic, T-Pain / Travis Scott / Future feel.
- **8–15** — modern melodic rap, still musical (Drake hooks, Roddy Ricch).
- **20–40** — transparent correction (R&B, sung verses).
- **Formant**: shift slightly opposite of the pitch move (a few cents) to keep the voice human. Travis-style stacks lower formant −0.5 to −1.5 semitones for darkness.
- **Waves Tune** is generally more transparent than Antares; engineers reach for it on R&B sung lead and Antares on melodic rap because that's the cultural reference sound.

### 1d. Doubles / triples
- **Doubles**: hard L/R or L35/R35, **−6 to −9 dB** under lead, HPF higher than lead (~150–200 Hz) to keep mud out of the sides.
- **Triples / harmonies**: pan wider, EQ duller (roll off above ~8 kHz), longer reverb.
- **Octave-down layer on hooks**: −8 to −12 dB, often with heavy LPF, adds weight without competing.
- Less air, less presence than the lead — the lead has to win the 3–6 kHz fight.

### 1e. Ad-libs
- Pan **off-center** (L20–60 / R20–60) opposite the section they answer.
- EQ **darker** than lead: roll off 6–8 kHz, sometimes HPF higher.
- Wetter: more reverb send, more delay send than lead.
- Often **more extreme** autotune (retune 0, chromatic scale) and heavier saturation than the lead.

### 1f. Vocal effects palette
- **Slap delay**: 40–120 ms, no feedback or 1 repeat, ~15–25% wet, hard-panned or mid. Avoid 16th/32nd-note values (gets masked by hats). 1/8-note often works at 90–110 BPM.
- **Throw delay**: 1/4 or dotted-1/8, automated on the last word of bars, 20–35% feedback, often **routed into a plate** so the tail washes out.
- **Plate reverb**: 1.5–2.5 s decay on lead; pre-delay timed to a **32nd note** (~31 ms at 120 BPM, ~26 ms at 140 BPM) so it doesn't smear the attack.
- **Hall / large plate**: 2.5–4.5 s with 20–40 ms pre-delay for the "Travis Scott" wash on ad-libs.
- **Room**: short (0.4–0.8 s) under the lead for body without smearing.
- High-damp the verb above 8–10 kHz.

### 1g. Vocal saturation
- **Soundtoys Decapitator**: "E" style at 10–20% drive on lead for analog edge; harder for ad-libs.
- **FabFilter Saturn / Black Box HG-2**: multiband on hooks.
- **RC-20 Retro Color**: noise + wobble for lo-fi vibe parallel tracks.
Saturation usually placed **post-compression, pre-effects** so it shapes tone but doesn't muddy the verb.

---

## 2. Drums / 808s

### 2a. 808s
- **Tune to the song's key** — the 808 *is* the bass; out-of-key 808s clash with the melody.
- **Split into sub + body layers**: HPF the "body" copy at ~80–100 Hz for click/grit; LPF the "sub" copy at ~120 Hz.
- **Distortion / saturation** on the body layer only (Decapitator, Saturn, RC-20). Adds harmonics that survive on phones/laptops.
- **Sidechain from the kick**: fast attack (1–5 ms), fast release (50–100 ms), 2–4 dB duck. Triggered by the kick to carve a hole.

### 2b. Kick layering
- **Modern trap**: punchy short kick layered with the 808's transient; the 808 carries the sustain.
- **Boom bap**: sampled break kick, often left dirty, slammed into a tape/SSL emulation.
- "In the box" engineers stack 2–3 kick samples (sub thump + body click + top transient), each HPF/LPF'd to its band.

### 2c. Snares / claps
- Plate reverb tail 0.6–1.5 s, pre-delay 20–40 ms.
- Transient shaper (SPL TD, Oxford Inflator) to add attack; 1–3 dB attack boost is plenty.
- Layer a clap with the snare; pan claps L/R slightly for width while snare stays centered.

### 2d. Hi-hats
- Pan main hat slightly off-center (10–20%); pan rolls/openers wider.
- Volume automation on every roll — modern trap hats live or die on dynamics.
- Tape saturation (J37, Studer A800 emulations) to smooth digital harshness.

### 2e. The 808-vs-kick conflict
Three concurrent fixes, used together:
1. **Sidechain** the 808 to the kick (above settings).
2. **EQ carving**: scoop the 808 around 60–80 Hz where the kick lives; scoop the kick at the 808's fundamental (~40–55 Hz).
3. **Mono the sub** (everything below ~100 Hz centered).

---

## 3. Low End

- **Mono < 100–150 Hz** on the mix bus (utility plugin / Brainworx bx_solo / Ozone Imager). Phase-safe on club systems, hits harder, translates to mono summing on big PAs.
- **HPF everything that isn't bass**. Vocals 80–120 Hz, guitars/keys 150–250 Hz, pads 200+ Hz, hi-hats 300–500 Hz.
- **Multiband compression on the 808** (e.g., split at 80 Hz / 250 Hz) tames sub blowups without crushing body.
- **Reference tracks**: Travis Scott *Astroworld*, Future *DS2*, Metro Boomin *Heroes & Villains* — A/B sub level on phones, in cars, on monitors.

---

## 4. Space / Depth

### Send architecture (standard 4-bus)
1. **Vocal plate** — short (1.5–2 s), pre-delay 30–50 ms, lead + doubles.
2. **Vocal hall/large** — long (3–5 s), wet, ad-libs + hooks only.
3. **Drum room** — 0.4–0.8 s, snare + clap + perc.
4. **Atmosphere/global** — long hall or shimmer, parallel on everything for cohesion.

### Pre-delay timed to BPM
At **140 BPM** (trap): 32nd = ~27 ms, 16th = ~54 ms.
At **90 BPM** (boom bap): 32nd = ~42 ms, 16th = ~83 ms.
Set pre-delay to one of these so the verb starts on a musical subdivision.

### Plate vs room vs hall
- **Plate**: vocals, snare, clap — bright, dense, classic record sound.
- **Room**: drums, percussion, occasional vocal body — adds realism, not "wash."
- **Hall**: hooks, ad-libs, pads — big and washy, **never on the lead verse** in modern hip-hop or it kills intelligibility.

### Slap delay timing
40–120 ms typical. ~80 ms is the workhorse "Drake/Travis" slap. Above 120 ms it sounds like a discrete echo. Always low-pass it (~6 kHz) and lightly saturate.

---

## 5. Mastering-Stage Thinking (in the mix)

### Mix-bus chain (typical order)
`Glue compressor → Saturation → Subtle EQ → Limiter (off or barely tickling)`

- **SSL bus comp**: 2:1, attack **30 ms**, release **Auto**, **2–4 dB GR** on peaks. 10 ms attack squashes transients; 30 ms preserves punch.
- **Mix-bus saturation**: Decapitator (subtle, ~5–15% drive), Waves NLS for console color, Kush Audio Sapphira for top-end harmonic excitement.
- **Loudness in the mix**: aim for **−6 dBFS peak** and roughly **−12 to −10 LUFS integrated** out of mixdown, leaving headroom for mastering.
- **Mastered streaming target for hip-hop/trap**: **−9 to −7 LUFS integrated**. Streaming normalizes (Spotify −14, Apple −16, Tidal −14, YouTube −13), but density at −8 LUFS still translates as "louder and fuller" after normalization. R&B targets are softer (−10 to −8 LUFS) to preserve dynamics.

---

## 6. Reference Loudness & Monitoring

- **Reference SPL**: ~85 dB SPL (A-weighted) at the listening position for critical decisions. Equal-loudness curves flatten near this level, so bass/treble balance is honest.
- **Cycle volumes**: do most balance work at **65–75 dB** (low) where mids dominate and arrangement problems surface; spot-check at 85 dB for low-end weight; brief checks at 95+ dB for excitement/distortion.
- **NS-10 myth**: they're brutal in the 1–4 kHz midrange, which is exactly where vocals and snares need to translate. Not "good speakers" — *diagnostic* speakers. Mix on them, A/B on a fuller pair (Genelec / Adam / ATC), then phone + earbuds + car.
- **Reference tracks**:
  - Trap: Travis Scott "Sicko Mode", Future "Mask Off", 21 Savage "a lot"
  - R&B: SZA *SOS*, Daniel Caesar *Freudian*, Brent Faiyaz *Wasteland*
  - Boom bap: Nas *Illmatic*, J Dilla *Donuts*, Griselda catalog
  - West Coast / TDE: Kendrick *DAMN.*, ScHoolboy Q *Blank Face*
  - Atlanta: Metro Boomin *Heroes & Villains*, Mike Will's Rae Sremmurd catalog.

---

## 7. Genre Sub-Variants

**Old-school boom bap** — sampler-sourced (SP-1200, MPC), drums "in your face" mixed loud, deep crunchy kick on 1/3, snappy snare on 2/4, hats simple. Tape saturation everywhere; vocals more dynamic, less autotune, mid-forward, often a single hard-panned slap delay. Low-end is kick-driven, not 808-driven.

**Modern trap (Atlanta — Metro Boomin / Mike Will)** — 808 is the bass *and* the kick. Hats with rolls and triplets, snare on 3, often layered claps. Metro's team works on an **SSL J-series desk**, hybrid analog mixing; Sony C-800G mics into Neve 1073 + Tube-Tech CL-1B documented for Metro/Travis sessions. Wet, washy hooks; dry verses.

**R&B** — More **dynamic range** preserved (target −10 to −8 LUFS), gentler compression (2:1, 2–3 dB GR), warmer reverbs (longer halls/plates) on the lead, wider background vocal stacks (often 6–10 voices spread L100/R100). Bass is melodic (sub-synth or electric bass) rather than 808-driven. Midrange focused on vocal warmth; less aggressive 3–6 kHz boost than rap.

**West Coast / TDE (Kendrick)** — Live-instrument hybrid, jazz-inflected, mids-forward. Drums have more swing and live room sound; vocals less autotuned, more dynamic; bass often electric or synth bass rather than pure 808. Wider stereo image than Atlanta trap.

**Atlanta (Mike Will / Metro)** — 808-dominant, dark, mids scooped on the beat to make room for the vocal. Heavy plate-into-hall on hooks; ad-libs panned hard with separate reverb buses. The "big vocal" stack: 1 lead + 2 doubles (L35/R35) + 1 octave-down + 2–4 panned ad-libs, each on its own FX bus.

---

## Confidence notes
- Vocal-chain order, EQ ranges, 808 sidechain practice, mono-summing low end, SSL bus comp settings, LUFS targets, and 85 dB SPL reference all corroborated by 2+ sources.
- Travis Scott-specific numbers (panning positions, formant amounts, exact retune ms) come predominantly from tutorial sites reverse-engineering the sound — treat as starting points, not gospel.
- Metro Boomin / Sony C-800G / Neve 1073 / Tube-Tech CL-1B chain is documented in Sound on Sound's Inside Track piece — primary-source-grade.

## Sources

Major Mixing, Sweetwater, EKmixmaster, Waves blog, Icon Collective, Mixelite, Flotown Mastering, Mixanalog, Sound on Sound (multiple), Mix With The Masters (Tom Elmhirst Travis Scott Vocal Production Workshop), Rys Up Audio, Cedar Sound, Dylan Droll, Sound Oracle, Safe House Studios, Mix & Master My Song, Reverb.com, Soundtoys, Music Guy Mixing, MyMixLab (Luca Pretolesi SSL course), Mixing Lessons, Beatstorapon, Mikesmixmaster, Yamaha Hub, MixAcademia, Wikipedia (Boom Bap).
