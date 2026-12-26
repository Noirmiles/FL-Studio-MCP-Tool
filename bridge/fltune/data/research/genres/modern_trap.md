# Modern Trap

> Sub-forward, half-time, autotune-soaked rap built around a distorted 808 and a brittle hi-hat ladder — loudness and atmosphere over dynamic range.

## Sonic signature

Modern trap (2015-2026, the Metro Boomin / Wheezy / Southside / TM88 / Mike Dean axis) is defined by the relationship between three elements: a saturated, pitched 808 acting as both kick-tail and bassline; a half-time backbeat (kick and snare programmed at half the perceived tempo) cut against fast triplet hi-hat figures; and a heavily processed vocal that sits as much "in" the track as "on top of" it. The instrumental bed is usually sparse — a single detuned pluck or bell loop, a dark pad, occasional orchestral string stab — leaving the 808 to carry both rhythm and harmony. Most tracks land between 140 and 160 BPM at the hat layer but feel like 70-80 BPM at the kick/snare layer, a half-time programming convention widely reported across instructional sources covering the genre [MusicRadar].

The mix is dense at the extremes — heavy below 80 Hz, sparkly above 8 kHz — and intentionally scooped through the low-mids. This produces a "U-curve" tonal balance that translates aggressively on phones and car systems, where the genre is primarily consumed. Sage Audio describes the contrast explicitly: low-pass the instrument groups and aggressively boost highs in the drum bus to make the drums pop against a darker bed [Sage Audio]. Reverb and delay tails on vocals and leads are filtered hard at both ends so they don't crowd the low end the 808 occupies or compete with the cymbal sparkle on top.

Production-side, modern trap is almost entirely DAW-native — FL Studio is the dominant tool for the producer lineage from Lex Luger and Southside through Metro, Wheezy, Pi'erre Bourne, and Cubeatz. The 808's pitch-glide bassline is built using FL Studio's piano-roll Slide notes, a technique repeatedly attributed to Metro, Wheezy, and Southside [AudioPlugin Deals]. Mixing and mastering is where outboard re-enters — Mike Dean has mixed/mastered every Travis Scott studio LP through *Utopia* (2023), and is associated with analog synth-heavy outros and a master chain that leans into clip/limit aggression rather than dynamic preservation [Tape Op #122; American Songwriter].

## Tonal balance & loudness

- **LUFS integrated target:** Roughly **-9 to -8 LUFS** integrated is widely reported as a working target for the genre, with some sources describing modern trap masters landing as hot as **-8 to -6 LUFS** at the cost of dynamics [Sage Audio; WTMH Studio]. Phat Suspekt and MasteringBox both note hip-hop/trap masters routinely run **3-6 LU hotter** than the streaming reference of -14 LUFS [Phat Suspekt; MasteringBox]. Be aware that streaming services normalize down to -14 LUFS (Spotify) or -16 LUFS (Apple Music) and an over-limited master will play back quieter *and* duller than a -10 LUFS master with intact transients [iZotope; MasteringBox].
- **True peak ceiling:** **-1 dBTP** is the standard ceiling for streaming-safe masters; Phat Suspekt specifies "peaks not higher than -1 dBTP" as the reasonable rap/trap target [Phat Suspekt].
- **Dynamic range typical:** Short-term LUFS commonly sits within ~2-4 LU of integrated — these are crushed masters by design. Phat Suspekt suggests "max short-term level of not more than -10 or -8 LUFS" as the workable upper bound [Phat Suspekt].
- **Sub frequency range:** 808 fundamentals widely cited at **35-60 Hz**; content below ~30-40 Hz is treated as rumble and high-passed to tighten the low end [Song Mix Master; Icon Collective]. Mono compatibility below ~120 Hz is the convention [WTMH Studio].
- **Specific frequency emphasis zones:**
  - **35-60 Hz** — 808 fundamental, the genre's defining shelf.
  - **80-120 Hz** — kick body and 808 upper harmonics; this is the area where 808 and kick fight and where most engineers carve.
  - **200-500 Hz** — typically scooped to keep the mix from muddying; vocals and snare body live here.
  - **5-8 kHz** — vocal presence/air and snare crack.
  - **10-16 kHz** — hi-hat sizzle, often boosted aggressively on the drum bus.

## Drums

### Kick selection / processing
Trap kicks are short, punchy, and tuned to sit *above* the 808 fundamental — typically samples with a transient click in the 2-5 kHz range and body around 80-120 Hz. Sage Audio's trap mixing breakdown describes EQ with a low-shelf/tilt to reduce click, then 1176-style compression with the fastest attack and release to distort the transient, often followed by an inflator-type plugin (Sonnox Oxford Inflator or equivalent) to bring up the inner detail [Sage Audio]. The kick's job is transient, not weight — the 808 carries the weight.

### 808 / sub bass approach (critical)
The 808 is the most important sound in a modern trap mix. Conventions across sources:

- **Pitch the 808 to the song's root note**, with decay shortened slightly past the rhythmic value for tightness [WTMH Studio]. Most producers re-pitch one sustained 808 sample across the bassline rather than detuning per note, which preserves the saturation character.
- **Distortion / saturation is mandatory.** A clean 808 disappears on phones and laptops. Producers consistently use a soft clipper or saturator to generate **mid/upper harmonics** so the note is audible on small speakers, while keeping the sub fundamental clean. Fruity Fast Distortion, Camel Crusher, Soundtoys Decapitator, and FabFilter Saturn 2 are commonly named [Internet Tattoo; Melodics]. Multiband distortion (e.g., Pro-MB or Saturn 2 in multiband mode) lets you keep the low band clean and distort only the 100 Hz-4 kHz range — this is the cleanest way to get a Metro-style 808 that reads on Airpods without losing club translation [Icon Collective].
- **Sidechain to kick.** Sidechain the 808 to the kick so it ducks **3-6 dB** during the kick transient — this is the genre-standard solution for kick/808 collisions. WTMH Studio recommends a dynamic EQ or multiband compressor keyed by the kick, **targeting only 60-120 Hz** so 808 body is preserved while kick transients punch through [WTMH Studio]. MusicRadar describes the same principle as a parallel distortion send where the sub is filtered out before re-blending [MusicRadar].
- **Mono below ~120 Hz.** Treat all sub-bass as mono. Side-channel content below 120 Hz cancels in mono playback (clubs, Bluetooth speakers, phone speakers) [WTMH Studio].
- **Bus considerations.** Some engineers run a parallel "808 distortion" bus alongside the clean 808, blending the harmonic version in for translation while the clean version handles the sub. Pensado has demonstrated a phase-flip duplicate trick that isolates the 808's filter ring for separate EQ/compression treatment [Pensado's Place].

### Snare layering convention (clap + snare stacks)
The half-time snare on beat 3 is virtually always a stack:
- A core 808/909-style snare sample on beat 3 (the "downbeat" of the half-time feel).
- A bright clap layered over it for treble presence and slap.
- Frequently, a second TR-808 clap on beats 2 and 4 emphasizing the "true" double-time grid against the half-time snare — MusicRadar describes this as a "symbiotic polyrhythm" that gives the beat its lift [MusicRadar].
- Optional rim/snap on top for ultra-bright transient.

Process the stack as a bus: short reverb (≤300 ms decay, high-passed at 200-300 Hz and low-passed around 8-10 kHz) to thicken without smearing, then 1176-style fast compression to glue and distort the transient [Sage Audio]. Pan the clap slightly off-center (±10-15%) against a centered snare for width.

### Hi-hat treatment (rolls, panning, velocity automation)
Hi-hats are the genre's signature rhythmic identifier:
- **Programming:** Core steady 1/8 or 1/16 closed hat, with triplet or 1/32 rolls inserted at bar transitions. FL Studio producers commonly use the piano roll's strum/chop utilities or an arpeggiator with automated Rate to generate rolls without hand-drawing every note [MusicRadar; Unison].
- **Velocity:** Randomize between roughly **60-100%** to avoid the machine-gun feel, with intentional swells (programmed velocity ramps from ~50 to ~100 across a roll) on the rolls themselves [Unison].
- **Off-grid timing:** Nudge select hats 10-20 ms off-grid to humanize [WTMH Studio].
- **Panning:** A subtle stereo treatment — main hat near center, with open hats, "tings," and percussion accents panned wider (±30-60%). Some producers automate pan position on rolls so the roll sweeps across the stereo field.
- **EQ:** High-pass everything below ~300-500 Hz, often a presence/air shelf above 10 kHz on the hat bus.
- **Reverb send:** Highly band-limited — WTMH recommends high-passing the hi-hat reverb send at **5 kHz** and low-passing at **12 kHz** so the verb tail lives in its own narrow window [WTMH Studio].

### Bus processing
Drum bus typically gets:
- **Glue compression** — slow attack (10-30 ms), medium release, 1.5-2:1 ratio, 1-2 dB GR. Plugin Alliance bx_console SSL or Cytomic The Glue style behavior is what producers chase. Waves SSL G-Bus is a common option in the Waves-owned user.
- **Tilt EQ or gentle subtractive EQ** through 250-500 Hz to keep the bus from muddying.
- **Saturation** — Plugin Alliance Shadow Hills Mastering Compressor's Discrete mode, Decapitator, or FabFilter Saturn 2 in subtle drive for cohesion.
- **Parallel drum bus** is common: a heavily compressed/distorted copy of the drum bus blended ~20% under the clean bus for impact without crushing the master.

## Vocals

### Treatment philosophy
Modern trap vocals are not "recorded then mixed" — they're a designed sound. Autotune is built into the writing and tracking process, not added after the fact. Seth Firkins (Future's longtime engineer) put it this way: Future never asks for autotune, "it's just part of his sound" — Firkins runs it during tracking so the artist hears the pitched return in headphones and performs to it [Red Bull Music Academy]. Travis Scott records similarly, with cavernous reverb and a quarter-note delay in the cue mix during tracking so he can perform into the space [Massive FM; Cedar Sound Studios].

The genre's vocal aesthetic is "voice as instrument in a synthetic room" rather than dry close-mic'd lead. The voice is tuned aggressively, doubled and pitched, soaked in plate/hall reverb, often filtered and distorted, and tucked into the bed at modest level relative to traditional pop mixing [Massive FM].

### Chain template (representative, sourced)
A defensible reference chain for the genre — values are starting points, not presets:

1. **Subtractive EQ** (FabFilter Pro-Q3) — high-pass 70-100 Hz, narrow cuts on resonances, gentle dip 250-400 Hz for mud, optional 3-5 kHz dip if harsh [Sage Audio].
2. **Autotune** (Antares Auto-Tune Pro / Waves Tune Real-Time) — set to song key, **retune speed at or near 0** (instant snap) for the obvious trap effect; modest retune (~10-20) for a more transparent version. Firkins notes both modes are routinely used on Future records [Red Bull Music Academy; Massive FM].
3. **Compressor 1** (Waves CLA-2A / IK T-RackS Opto) — slow opto-style compression, 3-5 dB GR for level consistency.
4. **Compressor 2** (Waves CLA-76 / FabFilter Pro-C2 / 1176 style) — fast FET, 4:1, ~3-4 dB GR for peak control.
5. **Tonal EQ** (Pro-Q3 or Plugin Alliance bx_console) — presence boost 3-5 kHz, air shelf 10-14 kHz, slight scoop wherever the vocal fights the lead loop.
6. **De-esser** (FabFilter Pro-DS or Waves Sibilance) — 6-9 kHz typical sibilance range.
7. **Parallel "smash" bus** — extreme ratio (10:1+), fast attack/release on an aux, blended under the dry vocal for density and grit [WTMH Studio].
8. **Master vocal saturation** — Decapitator or Saturn 2 light drive for harmonic excitation.

### Common reverb / delay choices
- **Plate reverb** — Soundtoys Little Plate, Valhalla Plate, or Waves Abbey Road Plates. Long decay (3-6 s common for Travis-style atmosphere) with pre-delay **20-40 ms** so the dry vocal stays intelligible [Massive FM].
- **Hall reverb** — FabFilter Pro-R or Valhalla VintageVerb hall mode for the "arena" sound on hooks.
- **Reverb send level** — typically **25-40% wet** on an aux send, never 100% wet on an insert [Massive FM].
- **EQ the verb returns hard** — high-pass the return at 300-500 Hz, low-pass around 7-10 kHz, so the tail doesn't fight the 808 sub or the hat sparkle.
- **Slap delay** — short (60-120 ms), often filtered aggressively top and bottom; EchoBoy, H-Delay, or stock Fruity Delay 3 are all reported [Massive FM].
- **Tempo-synced 1/4 or 1/8 dotted delay** — feedback ~25-40%, heavily filtered, often the same delay used in the cue mix during tracking.
- **Reverb/delay ducking** — sidechain the FX return to the dry vocal so wet swells happen between phrases without burying intelligibility [WTMH Studio].

### Genre-specific moves
- **Ad-libs panned hard L/R.** The Future/Metro convention: lead vocal centered, ad-libs duplicated and panned hard left and hard right (often ±70-100%), often with one side pitched up and one pitched down, or one dry and one heavily wet. They sit ~6-10 dB under the lead.
- **Ad-lib automation.** Pan automation sweeping ad-libs across the field is a Travis/Future signature [Studio 11 Chicago / Mixing.studio11chicago.com].
- **Doubles.** Lead vocal hooks are double- and triple-tracked, panned ~30-50% L/R, EQ'd darker than the lead so they sit behind. Harmony stacks get the same treatment but darker still.
- **Screwed pitch-downs.** Per-phrase pitch-shifted vocal layers (often -3 to -5 semitones) blended under the lead — common on Travis, Don Toliver, Future records.
- **Travis Scott "arena" verb.** Long plate/hall with darkened high end (low-pass 6-8 kHz on the return) — the verb is felt more than heard above the vocal [Massive FM].
- **Telephone / formant verses.** Filtered band-pass (300-3000 Hz) vocal passes for intro/outro/bridge sections, often the same vocal duplicated with distortion piled on.

## Synths / instruments

### Key conventions
Minor keys are dominant — natural minor and harmonic minor are by far the most common, with F minor, G minor, and C# minor cited as frequent choices for the lineage. Chord movement is minimal; many beats sit on a single minor chord or a two-chord loop with a pedal-tone bass [Melodigging — Terror Plugg notes; widely reported across producer tutorials].

### Sound design
- **Detuned plucks** — dual sawtooth oscillators in unison with detune, mono mode with glide, fast amp envelope for "zap." Serum, Sylenth1, and Nexus presets dominate this space [MusicRadar].
- **Dark pads / choirs** — detuned ensemble pads, sampled choir libraries, often with reverb baked in.
- **Bells and music boxes** — pitched up celesta, kalimba, music box samples (Pi'erre Bourne, Wheezy hallmark).
- **Detuned analog leads** — Omnisphere, Serum, KORG M1 (the famed "M1 organ" comeback), and vintage ROMpler patches.
- **Vinyl/lo-fi textures** — vinyl crackle, tape hiss, sometimes Decapitator or RC-20 added across the loop for grit.
- **Orchestral elements** — Wheezy and Metro lean cinematic with strings/horns; Spitfire Audio, Symphobia, and Cinematic Strings are commonly cited in the producer-tutorial space.
- **Mike Dean's synth signature** — Moog Voyager, Matriarch, and Grandmother for analog leads and outros; the *Utopia* synth solo language traces directly to this [Tape Op #122; Billboard].

### Layering approach
The melodic bed is typically one signature loop (the "main melody") plus a counter-melody or pad. Producers will:
- Layer the same melody at +1 octave with a brighter timbre for emphasis on the drop.
- Use a darker pad/string underneath for sustain.
- Sidechain the loop bus gently to the kick (1-2 dB GR) so the drums breathe through.
- Low-pass the instrument group around 6-8 kHz to give the drum bus its high-end real estate [Sage Audio].

## Signature reference tracks

- **Travis Scott — "SICKO MODE" (2018, *Astroworld*, mixed by Mike Dean).** Three-section structure with three different mix palettes; the verb-soaked vocal-as-atmosphere approach in the second section is the genre's vocal-design blueprint.
- **Travis Scott — "HYAENA" (2023, *Utopia*).** Mike Dean's signature analog synth outro tail; demonstrates the master-bus aggression of the *Utopia* mixes [Wikipedia: Hyaena (song)].
- **Future — "Mask Off" (2017, prod. Metro Boomin).** Flute loop sitting over a textbook Metro 808; canonical example of sparse melodic bed + carrying 808.
- **Metro Boomin & 21 Savage — "X" (2016, *Savage Mode*).** Defining mid-2010s Metro 808 tone and snare layering.
- **Future — "Life Is Good" feat. Drake (2019, prod. D. Hugo / OZ / Ambezza).** Two-beat structure showcasing modern trap drum balance and a clean Future autotune chain.
- **Travis Scott — "FE!N" (2023, *Utopia*).** Distorted vocal-as-percussion, aggressive sidechained 808.
- **Gunna — "Pushin P" feat. Future & Young Thug (2022).** Wheezy-adjacent Atlanta sound design — minor key bell loop, glided 808, ad-libs panned wide.
- **21 Savage & Metro Boomin — "Runnin" (2020, *Savage Mode II*).** Cinematic orchestral intro into Metro 808; demonstrates the cinematic-orchestral layering convention.

## Producer / engineer associations

- **Metro Boomin (Leland Wayne)** — defining producer of the era; signature glided 808s built in FL Studio, sparse cinematic melodic loops [Internet Tattoo; AudioPlugin Deals].
- **Wheezy (Wesley Glass)** — Future, Young Thug, Gunna; orchestral/string-forward production with hard 808s, FL Studio native.
- **Southside (Joshua Luellen)** — 808 Mafia co-founder; aggressive trap drum programming, FL Studio lineage from Lex Luger [AudioPlugin Deals].
- **TM88** — 808 Mafia; Lil Uzi Vert and Travis Scott collaborator.
- **Mike Dean** — mixer/master engineer/producer for Travis Scott (every studio LP through *Utopia*), Kanye, The Weeknd; analog Moog synth outros; aggressive analog-flavored masters [Tape Op #122; American Songwriter; Billboard].
- **MixedByAli (Derek Ali)** — TDE's defining engineer (Kendrick Lamar, SZA, ScHoolboy Q, Baby Keem); pioneered the "human music" mix philosophy and dynamic vocal staging (e.g., the swept high-pitched-vocal panning on "Swimming Pools") [Rap Radar; Billboard; Trapital].
- **Seth Firkins (d. 2017)** — Future's longtime engineer/vocal producer; codified the autotune-in-the-cue-mix tracking approach widely emulated since [Red Bull Music Academy].
- **Pi'erre Bourne** — Playboi Carti, music-box/bell-led melodic palette, distinctive lo-fi mix character.

## Common applications for hip-hop/R&B producers

If you're mixing a modern trap record in FL Studio with the Waves / FabFilter / Plugin Alliance / IK toolkit you have, the highest-leverage moves are at the **kick/808 relationship** and the **vocal-as-atmosphere** treatment. Spend disproportionate time on those two before anything else. For the 808: pitch it to the song's root, shorten the decay so it doesn't smear under the next note, run FabFilter Saturn 2 or Decapitator in multiband mode to add 200 Hz-3 kHz harmonic content while leaving the sub clean, and sidechain it to the kick with FabFilter Pro-MB keyed to the kick on the 60-120 Hz band only (3-6 dB GR, fast attack, fast release). Verify the low end in mono with Pro-Q3's analyzer in M/S — anything below ~120 Hz must be mono.

For vocals, build the chain *in tracking* if you can: print autotune (or use Waves Tune Real-Time on the input) and feed the artist a cue with a plate and a quarter-note delay so they perform into the space. On the mix side, do your subtractive EQ first (Pro-Q3 high-pass, mud cut, de-ess), then serial compression (CLA-2A style → CLA-76 style), then a tonal EQ for presence and air, and finally send to a long plate (Soundtoys Little Plate or Valhalla Plate at ~30% wet, pre-delay 20-40 ms, return EQ'd high-pass 300 Hz / low-pass 8 kHz) and a filtered slap. Duplicate ad-libs hard L/R, drop them 6-10 dB under the lead, and automate one of them swimming across the stereo field on key moments.

For the master, resist the urge to chase -6 LUFS. The genre's loudness war is real, but streaming normalization is realer — a -10 LUFS master with -1 dBTP, intact transients, and clean low end will translate better than a -7 LUFS master that's been clipped flat. Reach for the loudness with a clipper *before* FabFilter Pro-L2 (dynamic algorithm, oversampling on, true peak ceiling -1 dBTP) rather than burying the limiter [Sage Audio; Phat Suspekt]. Reference against streamed trap masters (not the file you bounced — the actual Spotify return) to gauge perceived balance after normalization.

## Sources

- [Tape Op #122 — Mike Dean: Hip-Hop Production Master](https://tapeop.com/interviews/122/mike-dean) — Mike Dean's mixing philosophy (kick/snare/vocals first), synth gear list (Moog Voyager/Matriarch/Grandmother, Korg M3/Trinity/Triton), tracking approach.
- [Sage Audio — How to Mix Trap](https://www.sageaudio.com/articles/how-to-mix-trap) — Concrete trap mixing chain: -9 LUFS target, 1176-style transient distortion on kick, sidechained EQ on 808, master chain with clipper + Pro-L2.
- [MusicRadar — 10 tricks every trap producer should know](https://www.musicradar.com/tuition/tech/10-tricks-every-trap-producer-should-know-638684) — Tempo conventions (140-160 BPM half-time), 3-layer 808 (click/knock/sub), snare-clap polyrhythm convention, +2 dB drop automation.
- [Massive FM — Inside Travis Scott's Vocal Chain](https://massivefm.com/inside-travis-scotts-vocal-chain-autotune-reverb-delay-and-the-space-around-the-voice/) — Pre-delay 20-40 ms, 25-40% wet sends, plate/hall reverb selection, serial compression, ad-lib treatment.
- [Cedar Sound Studios — How to Mix Vocals Like Travis Scott](https://www.cedarsoundstudios.com/blogs/news/how-to-mix-your-vocals-like-travis-scott-mixing-guide) — Vocal-as-instrument philosophy, plate vs hall selection, layering approach.
- [Red Bull Music Academy — Seth Firkins on being Future's Vocal Producer](https://daily.redbullmusicacademy.com/2017/08/seth-firkins-interview/) — Autotune-in-tracking workflow, headphone cue mix with plate + 1/4 delay, vocal layering philosophy.
- [WTMH Studio — 10 Trap Mixing Secrets](https://wtmhstudio.com/trap-mixing-advanced-techniques/) — M/S 808 EQ at 35-60 Hz/100-200 Hz, mono below 120 Hz, hi-hat verb send 5-12 kHz band, -8 to -6 LUFS targets, parallel vocal smash.
- [Icon Collective — 808 Mixing Tips](https://www.iconcollective.edu/808-mixing-tips) — Sub cut below 40 Hz, conflict cut below 120 Hz on layered octave, multiband distortion approach for 808s.
- [Phat Suspekt — Loudness for Hip-Hop Mastering](https://phatsuspekt.com/loudness) — Trap/rap integrated -12 LUFS, -1 dBTP, short-term -10/-8 LUFS upper bound.
- [MasteringBox — Mastering for Streaming](https://www.masteringbox.com/learn/mastering-for-streaming) — Streaming normalization targets, true-peak ceilings, why hot masters get turned down.
- [iZotope — Mastering for Streaming Platforms](https://www.izotope.com/community/blog/mastering-for-streaming-platforms) — Spotify/Apple/Tidal normalization behavior and target LUFS.
- [Tape Op — Modern Loudness](https://tapeop.com/interviews/126/modern-loudness) — Industry overview of streaming-era loudness practice.
- [Pensado's Place — How to Mix 808s](https://www.pensadosplace.tv/how-to-mix-808s/) — Phase-flip duplicate trick to isolate 808 filter ring; SPL De-Verb on 808 duplicates.
- [Gearspace — Metro Boomin Techniques thread](https://gearspace.com/board/rap-hip-hop-engineering-and-production/967697-metro-boomin-techniques.html) — Engineer/producer community discussion of Metro's 808 saturation and layering practice.
- [Internet Tattoo — What VST Plugins Does Metro Boomin Use](https://www.internettattoo.com/blog/what-vst-plugins-does-metro-boomin-use) — Plugin associations: Decapitator, Saturn 2, FL Studio native chain.
- [AudioPlugin Deals — FL Studio Trap Music Production](https://audioplugin.deals/blog/music-producers-fl-studio-trap-music-production/) — FL Studio Slide-note 808 technique attributed to Metro/Wheezy/Southside; producer lineage.
- [Rap Radar — MixedByAli interview](https://rapradar.com/features/rap-radar-interviews-mixed-by-ali/) — TDE engineer's career and mixing philosophy.
- [Billboard — MixedByAli interview](https://www.billboard.com/music/rb-hip-hop/mixedbyali-interview-8548107/) — TDE mixing, Roddy Ricch work, current practice.
- [Trapital — MixedByAli podcast](https://www.trapital.com/episodes/mixedbyali-on-mixing-music-opening-opportunities-for-others-and-founding-a-startup) — Mixing techniques and panning ("Swimming Pools" example).
- [Unison — Hi-Hat Rolls Guide](https://unison.audio/how-to-create-hi-hat-rolls/) — Velocity randomization 60-100%, programming approach for trap hat rolls.
- [Icon Collective / Song Mix Master — 808 sub frequency ranges](https://songmixmaster.com/how-to-mix-an-808-bass-in-trap-hip-hop-music) — 35-60 Hz fundamental, below-30 Hz as rumble.
- [American Songwriter — Mike Dean mixing Utopia](https://americansongwriter.com/travis-scotts-utopia-is-being-mixed-and-mastered/) — Confirms Mike Dean mix/master credit on Travis Scott catalog.
- [Billboard — Mike Dean on Kanye, synth outros](https://www.billboard.com/music/features/mike-dean-producer-kanye-west-the-idol-synths-interview-1235433506/) — Analog synth signature, outro philosophy.
