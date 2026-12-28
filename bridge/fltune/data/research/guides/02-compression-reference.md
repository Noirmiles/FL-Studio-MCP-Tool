# Compression Reference: Hip-Hop & R&B Mix Engineering

A working reference for compression decisions on vocals, drums (kick/snare/808), and bass in modern hip-hop and R&B. Settings are starting points, not laws.

---

## 1. Attack Time — Shaping the Transient

Attack time is the delay between the signal crossing the threshold and the compressor reaching full gain reduction. Psychoacoustically, the first 5–50 ms of any sound carries the perceived **punch, snap, and articulation**. Whatever passes through during the attack window is uncompressed — so attack time is, in practice, a **transient-shaper control**.

**The decision tree:**
- *Want punch / snap / definition?* → **Slower attack** (let the transient through, clamp the body).
- *Want to glue / tame / smooth?* → **Faster attack** (clamp the transient, even out the body).
- *Want distortion / "grab"?* → Very fast attack on a FET (1176) at high ratios — the attack catches the leading edge and adds harmonic colour.

### Vocals (Hip-Hop / R&B Lead)
- **Typical range: 3–30 ms.** Rap vocals with hard consonants ("k", "t", "p") need the attack slow enough (10–30 ms) to let the consonant through, otherwise the diction goes mushy. Sung R&B leads can take faster attacks (3–10 ms) because sustained notes have less critical transient information.
- **Fastest 1176 attack (knob at 7)** is actually used to *grab* the transient and add FET color, not to tame it gently — this is the classic Chris Lord-Alge / Serban Ghenea move.

### Kick
- **20–50 ms attack** preserves the click/beater attack. Faster than 10 ms and the kick loses its front end and turns into a "thud."

### Snare
- **10–30 ms** preserves the crack. Engineers chasing the "1176 snare slam" deliberately use the *slowest* attack (knob fully counter-clockwise = position 1 on an 1176) with the *fastest* release (knob fully clockwise = position 7). This lets every transient through and shapes the body/decay.

### 808
- 808s are mostly sustain, almost no transient. Attack times 10–30 ms are common; you're not really protecting a transient, you're letting the pitch envelope establish before clamping. For sidechain-from-kick ducking, attack drops to **0.1–5 ms** so the duck happens *instantly* on the kick hit.

---

## 2. Release Time — Recovery and Groove

Release controls how fast the compressor lets go. Too fast = distortion and pumping on low-frequency content. Too slow = the compressor never recovers and the mix sounds choked. The sweet spot **breathes with the tempo of the song**.

**Rhythmic timing:** A common trick — set release so the GR meter returns to 0 just before the next downbeat or syllable. At 90 BPM, an eighth note ≈ 167 ms; quarter ≈ 333 ms. Vocal and drum bus releases often land near these values for a reason.

### Vocals
- **40–250 ms** for a lead. Faster releases (40–80 ms) feel "in your face" and aggressive — good for trap and drill where the vocal sits hot and forward. Slower (150–250 ms) feels smoother, more "sung."
- **Auto release** on 1176 / SSL / LA-2A is program-dependent and almost always musical — start there if unsure.

### Bus Compression (Drums / Mix Bus)
- **SSL bus comp:** Classic glue setting is **2:1, attack 10 or 30 ms, release Auto (or 0.3 s), 1–3 dB GR**. The Auto release on the SSL is famously musical because it tracks program material. Engage the **80–150 Hz sidechain HPF** so the kick doesn't dominate the GR.
- **LA-2A** (opto, on a vocal or bass bus): fixed two-stage release — ~60 ms initial recovery for the first 50% of GR, then several seconds to fully release. This is *why* the LA-2A sounds smooth: it doesn't pump on syllabic content.

### 808 Multi-Band Release
- On the **low band (sub, below ~120 Hz)**: release **80–150 ms** — fast enough to recover between hits, slow enough to avoid sub-bass distortion.
- On the **body band (200–400 Hz)**: release **60–100 ms**, 2:1 ratio, < 3 dB GR. Tames boom without flattening the punch.

---

## 3. Ratio — How Hard You Clamp

| Ratio | Behavior | Use |
|---|---|---|
| 1.5:1 – 2:1 | Gentle leveling | Mix bus, vocal bus, sub-mix glue |
| 3:1 – 4:1 | Standard control | Lead vocals, individual drums |
| 6:1 – 8:1 | Aggressive | Hip-hop lead vocal peak control, snare, sidechain |
| 10:1 – 20:1 | Limiting | Parallel "NY" drum bus, peak catching |
| ∞:1 (All-Buttons) | FET smash | Room mics, parallel drum smash, vocal effect |

**Hip-hop lead vocals** commonly sit at **4:1** for the first stage (1176) and the equivalent of 3:1 (peak reduction ~5) on the LA-2A second stage. Rap vocals that need to stay forward-and-flat get pushed to **8:1** with 6–10 dB of GR on the 1176.

**Parallel ("NY") compression** ratios are aggressive on purpose — **10:1 to 20:1**, attack ≈ 0 ms, release ≈ 50–100 ms, smashing 10–20 dB GR — then blended underneath the dry signal at –10 to –6 dB.

---

## 4. Knee — Soft vs. Hard

- **Soft knee:** Compression ramps in gradually as the signal approaches threshold. Smoother, more transparent. Use on **lead vocals**, **bass**, **mix bus** — anywhere you want control without hearing the compressor work.
- **Hard knee:** Compression engages abruptly at threshold. More obvious, more "grabby." Use on **drums** (kick, snare) where you want predictable peak control and a touch of pumping character, and on **sidechain duckers** where the clamp is the effect.

The 1176 has a hard knee. The LA-2A has a very soft, program-dependent knee. The SSL bus comp is hard at high ratios but acts soft-knee-ish at 2:1.

---

## 5. Sidechain Compression in Hip-Hop

### Kick / 808 Ducking (the core hip-hop move)
The 808 and kick occupy the same low-end real estate. Without ducking, they phase-cancel and the low end disappears on club systems.

**FabFilter Pro-C 2 starting settings (808 ducked by kick):**
- Style: **Punch** or **Clean**
- Ratio: **3:1 – 5:1**
- Attack: **0.1–1 ms** (immediate)
- Release: **50–150 ms** (time to the next 16th/8th note)
- Threshold: targeting **3–6 dB GR** on each kick hit
- Sidechain HPF: **80–200 Hz** so only the kick fundamental triggers, not its sub tail
- Lookahead: **3–5 ms** if available
- Range/Hold: use Range to cap the duck depth so it doesn't kill the 808 envelope

### Daft Punk-style Pumping
For deliberate, audible pump (mostly French-house / EDM but borrowed into trap-EDM crossovers): ratio **8:1+**, attack **0 ms**, release **150–400 ms**, 6–12 dB GR, often triggered by a ghost kick on a muted channel.

### Vocal De-Essing via Sidechain
Pro-C 2 with sidechain EQ boosting 5–8 kHz on the trigger input, fast attack/release, 2–4 dB GR — controls sibilance without dulling the whole vocal.

---

## 6. Compressor Types and Character

### 1176 (FET, fast)
- Attack **20 µs – 800 µs** (fastest in the studio). Release 50 ms – 1.1 s.
- Use: **vocal transient control**, snare slam, parallel drum smash, bass grab.
- Color: aggressive, slightly distorted, "forward." Adds harmonics at high input.
- Knob trap: on hardware/UA emulations, **higher attack number = faster attack** (counter-intuitive).
- Classic moves: **All-buttons-in** for room mics and aggressive vocal FX; **4:1, attack 4, release 7** for a lead vocal first-stage.

### LA-2A (Opto, slow)
- Fixed attack ~10 ms, two-stage release (~60 ms / several seconds).
- Use: **smooth vocal leveling**, bass, anything that needs invisible 3–6 dB of GR.
- Color: warm, tube-y, frequency-dependent (releases faster on highs). Cannot do fast transient work — pair it after an 1176.

### SSL Bus Comp
- Use: **mix glue**, drum bus, sub-mixes.
- Color: punchy, tightens low-mids, slight forward midrange.
- Classic: **2:1 or 4:1, attack 10 or 30 ms, Auto release, 2–4 dB GR.**

### Distressor (EL8)
- Versatile — does 1176-style FET, LA-3A-style opto-ish, plus saturation modes (Dist 2 = 2nd harmonic / tube; Dist 3 = 3rd harmonic / tape).
- Use: bass (**6:1, attack 5, release 4, Dist 2**), drum bus (**4:1, attack 4, release 0, HP sidechain, Dist 3**), vocals (**Opto mode, slow attack, 6:1**).

### dbx 160 (VCA)
- Use: **kick and snare**. Reputation for "thwack" and snap.
- Color: punchy, slightly aggressive, fast — adds the crack to a snare and the slap to a kick. 4:1, threshold for 4–6 dB GR.

---

## 7. Serial Compression — The Hip-Hop Vocal Chain

Standard modern rap/R&B lead chain:

**Stage 1 — 1176 (peak catcher)**
- Ratio **4:1** (or 8:1 for aggressive trap)
- Attack: **7** (fastest) for color, or **4** for diction preservation
- Release: **5–7** (fast)
- Target: **3–6 dB GR on peaks only**

**Stage 2 — LA-2A (leveler)**
- Peak Reduction until you see **2–4 dB GR averaged**
- Compress mode (not Limit)
- This smooths what the 1176 left and adds tube/opto warmth.

**Stage 3 — Clean digital comp or limiter (Pro-C 2, Renaissance Comp, or a soft limiter)**
- Ratio 2:1, soft knee
- 1–2 dB GR for final consistency before delays/reverbs

**Total GR across chain: 8–12 dB**, but no single comp does more than 6. This is the secret — small amounts at each stage sound natural; one comp doing 10 dB sounds choked.

**Optional Stage 0:** Subtractive EQ → de-esser → *then* the comp chain. Compressing a sibilant or muddy signal multiplies the problem.

---

## 8. Parallel Compression — Punch Without Sacrifice

### Drum Parallel Bus (NY Trick)
- Send kick, snare, room (and sometimes hats) to an aux.
- Insert an 1176 or SSL-style comp.
- **1176: All-Buttons-In (or 20:1), attack 7 (fastest), release 7 (fastest), 10–20 dB GR.**
- Blend the parallel bus underneath the dry drums at **–10 to –6 dB**. You hear weight and sustain without losing the dry transient.

### Vocal Parallel ("New York Vocal")
- Lead vocal → parallel aux → aggressive comp (1176 8:1 or Distressor 6:1, 6–10 dB GR) → optional saturation (Decapitator, Sausage Fattener).
- Blend underneath at –12 to –8 dB. Adds presence, body, and "in-your-face" without flattening the lead.

### 808 Parallel
- 808 → aux → multi-band comp or Distressor with HPF sidechain, 6:1, hard clamp on body, **blend in 15–25%**. Adds mid-bass weight for laptop speakers and earbuds while preserving the sub for clubs.

---

## Cheat Sheet — Starting Points

| Source | Comp | Ratio | Attack | Release | GR |
|---|---|---|---|---|---|
| Rap lead (stage 1) | 1176 | 4:1 | 7 (fast) | 6 | 4–6 dB peaks |
| R&B lead (stage 1) | 1176 | 4:1 | 4 | 5 | 3–5 dB |
| Vocal stage 2 | LA-2A | (fixed) | — | — | 2–4 dB avg |
| Kick | dbx 160 / 1176 | 4:1 | 20–30 ms | 80 ms | 3–5 dB |
| Snare | 1176 | 4:1 | 1 (slow) | 7 (fast) | 4–8 dB |
| Snare alt | dbx 160 | 4:1 | — | — | 4–6 dB |
| 808 (tone shape) | Distressor / Pro-C | 4:1 | 10–30 ms | 100 ms | 2–4 dB |
| 808 multi-band body | Pro-MB | 2:1 @ 200–400 Hz | 10 ms | 90 ms | < 3 dB |
| 808 sidechain | Pro-C 2 | 4:1 | 0.5 ms | 80 ms | 4–6 dB on kick |
| Bass DI | LA-2A or Distressor | 4:1 (Distressor) | 5 | 4 | 4–6 dB |
| Drum bus parallel | 1176 All-Btn | ∞:1 | fastest | fastest | 15–20 dB |
| Drum bus glue | SSL | 2:1 | 30 ms | Auto | 1–3 dB |
| Mix bus | SSL | 2:1 | 10 or 30 ms | Auto | 1–2 dB |

---

## Sources

- [Vocal Serial Compression With 1176 & LA-2A — Song Mix Master](https://songmixmaster.com/vocal-compression-with-2-compressors-the-1176-la-2a)
- [Compression Basics: 1176 into LA-2A on Vocals — Pro Audio Files](https://theproaudiofiles.com/video/compression-basics-1176-into-la-2a-on-vocals-cl1-b-on-keyboards/)
- [1176 Settings on Vocals — Greg Wells / Puremix](https://www.puremix.com/blog/1176-settings-on-vocal-greg-wells)
- [Using the 1176 on Vocals — WeTheSound](https://wethesound.io/blogs/infos/using-the-1176-on-vocals-a-guide-to-perfect-compression)
- [Best 808 Sound Design Tricks — Unison](https://unison.audio/808-sound-design/)
- [808 Mixing Tips — Icon Collective](https://www.iconcollective.edu/808-mixing-tips)
- [Mixing 808s Complete Guide — Valleytainment](https://valleytainment.com/blog/mixing-808s-complete-guide.html)
- [How to Sidechain Kick and 808 — Integraudio](https://integraudio.com/how-sidechain-kick-and-808/)
- [Bass Compression Cheat Sheet — Audiospectra](https://audiospectra.net/bass-compression/)
- [How to Compress a Snare Drum Properly — Mastering The Mix](https://www.masteringthemix.com/blogs/learn/how-to-compress-a-snare-drum-properly)
- [DBX 160A Review — Sine-Post Audio](https://sine-post.co.uk/2016/07/11/dbx-160a-hardware-compressor-review/)
- [Parallel Compression: Slamming Drums — Nail The Mix](https://www.nailthemix.com/parallel-compression)
- [1176 Settings for Punchy Snare — Gearspace](https://gearspace.com/board/high-end/39610-1176-settings-punchy-rock-snare.html)
- [SSL Bus Compressor Settings for Mix Glue — Nail The Mix / Andrew Wade](https://www.nailthemix.com/andrew-wade-master-bus-compression)
- [SSL Bus Compressor Guide — Waves](https://www.waves.com/how-to-use-ssl-bus-compressor-classic-mix-glue)
- [SSL Bus Compressor — Fab Dupont / Puremix](https://www.puremix.com/blog/fab-dupont-ssl-bus-compressor)
- [Parallel Compression for Punch & Fatness — Samples From Mars](https://samplesfrommars.com/blogs/tips-tricks/17081303-use-parallel-compression-to-achieve-punch-fatness)
- [NY Compression Presets — Waves Audio](https://www.waves.com/new-york-compression-presets-chain)
- [What Is the NYC Drum Trick? — Soundfly Flypaper](https://flypaper.soundfly.com/tips/what-is-the-nyc-drum-trick/)
- [Inventor Insights: Dave Derr's Distressor Tips — SonicScoop](https://sonicscoop.com/inventor-insights-dave-derrs-tips-tricks-for-the-empirical-labs-distressor/)
- [Rich Keller's Vocal Distressor Settings — Puremix](https://www.puremix.com/blog/rich-kellers-vocal-distressor-settings)
- [Empirical Labs Distressor Manual](https://www.empiricallabs.com/wp-content/uploads/distressor_manual.pdf)
- [Sidechain Compression Using FabFilter Pro-C 2 — Black Ghost Audio](https://www.blackghostaudio.com/blog/how-to-apply-sidechain-compression-using-fabfilters-pro-c-2)
- [Hard Knee vs Soft Knee Compression — Music Guy Mixing](https://www.musicguymixing.com/hard-knee-soft-knee-compressor/)
- [Understanding the Knee Setting — Mixing Lessons](https://www.mixinglessons.com/knee-setting-on-a-compressor/)
- [Understanding the Compressor Knee — Bobby Owsinski](https://bobbyowsinskiblog.com/compressor-knee-parameter/)
