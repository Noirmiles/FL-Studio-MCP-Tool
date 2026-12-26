# Waves C4 Multiband Compressor

> The four-band workhorse that turns a tonal problem into a dynamic one — surgical fixes without the EQ scar.

## What it does
A four-band dynamics processor with phase-compensated crossovers. Each band has independent threshold, Range (Waves' dual ratio + max-gain-change control), attack, release, and gain. Dynamics bypassed, it collapses into a four-band focusing EQ; with positive Range, it becomes an upward expander. Character is clean and surgical rather than colored — which is why it has lived in pro mix templates since 1998. Reach for it when a single full-band comp would over-duck the lows or smear the highs.

## Typical chain position
- Vocal insert: after corrective EQ and main comp, before (or replacing) the de-esser.
- Drum bus insert: after glue comp, policing 200–400 Hz mud and 2–4 kHz cymbal harshness without touching kick/snare body.
- 808 / bass bus: after saturation, before the limiter — controls sub sustain independent of pluck attack.
- 2-bus: light touch, usually only the low band active. Almost always an insert, not a send.

## Typical settings ranges
- Crossovers: 4 user-adjustable bands, defaults ~100 Hz / ~750 Hz / ~5 kHz.
- Attack: 0.5–500 ms per band. Sibilance 0.5–3 ms; drum bus low 10–30 ms; mix bus 30–80 ms.
- Release: 5–3000 ms per band, plus ARC (auto) and opto-style smooth. Vocal high 30–100 ms; mix bus low 200–500 ms.
- Threshold: -80 to 0 dB per band (musical range ≈ -40 to -10 dB).
- Range: -18 to +18 dB per band. Negative = downward comp (ratio + max GR). Positive = upward expansion to that ceiling.
- Per-band Gain and Output Gain: ±18 dB.
- Ratio: program-dependent via Range — Range -8 dB can behave like 4:1 on a verse, 6:1 on a chorus.
- Behavior: Opto vs Electro. Band solo for diagnosis. Internal or external sidechain.

## Pro moves
- High-band de-esser: solo band 4 at 5–7 kHz (women) / 4.5–6 kHz (men), Range -6 to -10 dB, attack 0.5–1 ms, release 30–50 ms. Cleaner than a single-band de-esser — the rest of the air sails through.
- Pensado vocal move: C4 as second comp on the lead — 1–2 dB GR on chest (~200–400 Hz), 2–4 dB on presence (~3–6 kHz).
- Upward expansion on snare body: positive Range (+3 to +5) on 150–300 Hz, threshold just under hits — adds weight without retriggering on cymbals.
- External sidechain ducking: kick into the sidechain, low band only — frequency-selective ducking, far cleaner than full-band.
- Solo-and-sweep: solo each band to locate resonance, narrow the crossover, compress only there.

## Common mistakes
- Trusting factory crossover defaults on every source.
- Confusing Range with Ratio — chasing a dB number instead of listening.
- Fast release on the low band; sub needs 200 ms+ or it pumps and distorts.
- Expecting it to add warmth or character. It will not.
- Engaging all 4 bands hard at once — phase artifacts at the crossovers become audible under heavy GR despite phase compensation.

## Engineer associations
- Dave Pensado — vocal multiband is template; ships C4 presets.
- Tony Maserati — Waves tutorial uses C4 as dynamic EQ on lead vocals.
- Chris Lord-Alge — C4 / C6 on vocals and drum sub-buses in aggressive rock mixes.
- Andrew Scheps — advocate of frequency-selective dynamics on bass and parallel chains.
- Ross Hogarth, Dave Aron, Scott Gershin — factory preset contributors.

## Hip-hop / R&B applications
- Rap vocal chain: dynamic EQ → LA-2A-style comp → C4 → limiter. Band 3 (~3–6 kHz) 2–4 dB GR for shouty chorus push; band 4 (~6–8 kHz) 4–6 dB for sibilance.
- 808 bus: low band under ~80 Hz, Range -6 dB, attack 20 ms, release 400 ms. Optional: kick into external sidechain for tight low-end ducking.
- Drum bus mud control: 200–400 Hz, Range -3 dB — fixes buildup when trap hats, 808, and sampled break collide.
- Chest resonance on rap vocals: 200–300 Hz, Range -2 to -4 dB, attack 10 ms, release 150 ms — kills closed-mic boom without thinning quiet sections.
- Trap master bus: only low band active, Range -2 dB, ~1 dB GR on loudest 808s — saves headroom for the limiter.

## Sources
- https://www.waves.com/plugins/c4-multiband-compressor — product page; 4-band up/down expansion, Range as Waves-exclusive control, opto release.
- https://www.waves.com/multiband-compression-beginners-guide — Waves guide; band-3 de-esser at 6.5 kHz, band-4 air.
- https://www.waves.com/vocal-multiband-compression-with-c4 — Tony Maserati C4-as-dynamic-EQ on lead vocals.
- https://homerecording.com/bbs/threads/c4-multiband-compressor-range-vs-ratio.398716/ — Range as program-dependent ratio + max-GR limiter.
- https://www.bhphotovideo.com/c/product/868581-REG/Waves_C5_C4N4A_C4_Multiband_Dynamics.html — specs: attack 0.5–500 ms, threshold -80 to 0 dB, gain ±18 dB.
- https://www.musicguymixing.com/multiband-compressor-de-esser/ — multiband-as-de-esser (7–8 kHz sibilance center).
- https://www.waves.com/808-mixing-tips — multiband 808/kick/bass bus dynamics under 100 Hz.
