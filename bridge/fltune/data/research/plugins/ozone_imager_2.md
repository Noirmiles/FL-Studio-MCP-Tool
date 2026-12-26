# iZotope Ozone Imager 2

> Free mono-compatible multi-band stereo widener with Stereoize mono-to-stereo conversion.

## What it does
Ozone Imager 2 is a free stereo width plugin pulled from iZotope's Ozone mastering suite. It offers two related jobs: per-band Width (M/S side-channel gain) across up to four frequency bands, and Stereoize, which fabricates stereo from a mono source. Stereoize I uses Haas-style decorrelation — a short delayed copy of the mid signal injected into the sides, giving a colored, phasey character that suits synths, guitars, and pads. Stereoize II uses velvet-noise convolution decorrelation, which preserves transients and stays cleaner at higher amounts. Both Stereoize modes are designed to remain mono-compatible: collapsed to mono, the side content cancels rather than comb-filtering against the original. Width works the same way — it scales side-channel gain rather than reversing polarity, so a -100 band collapses to true mono and +100 boosts sides up to +6 dB without phase flipping. Three vectorscope views (Polar Sample, Polar Level, Lissajous) plus a correlation meter let you watch what the processing is doing in real time.

## Typical chain position
Insert on a bus, group, or master — late in the chain. Place Imager after dynamics, EQ, and any saturation, because compressors and saturators alter L/R balance and can re-narrow or skew anything you set earlier. On the master, it sits near the end, before the limiter. Always A/B with the correlation meter visible and the mono check engaged: if correlation drops below about +0.3 on full-mix material, or the low band shows lateral spread on the vectorscope, you've gone too wide. On instrument buses (hats, FX returns, BVs), it can sit anywhere after the source's own tone shaping.

## Typical settings ranges
- Width per band: -100 (mono) to +100 (+6 dB side); useful range -40 to +40 on a master, up to +60 on instrument buses.
- Bands: 1 to 4 (default 4). Use "Learn" to auto-place crossovers at spectral minima.
- Low crossover: 100–250 Hz (kick/sub vs body).
- Low-mid crossover: 500 Hz – 1.2 kHz.
- High crossover: 4–8 kHz (presence vs air).
- Stereoize amount: 25–60% balanced; 70%+ is an effect.
- Stereoize time/recovery: short (Mode II) for transient-safe widening on percussion; longer (Mode I) for pads and sustained synths.
- Master-bus Stereoize: usually off; if on, keep ≤25%.
- Correlation target on full mix: +0.4 to +0.9.

## Pro moves
- Hard-mono the low band: set crossover ~120–150 Hz and pull that band to -100. Kick, sub, 808 stay locked center; everything above can widen freely.
- Open the top: crossover at ~8 kHz, band Width +20 to +40 on cymbals, air, and reverb tails. Sounds bigger without smearing the midrange.
- Stereoize II on mono synths and Rhodes: 40–55% amount, mono input, sits in the stereo field without doubling tricks or reverb wash.
- Multi-band on the master: 4 bands, "Learn" the crossovers, then keep low at -100 to -50, low-mid 0, high-mid +10 to +20, top +15 to +30. The "rose" shape — narrow bottom, wide top.
- Mono-compat check pass: solo Imager, toggle the host's mono button (or set Width to -100 on all bands momentarily). Compare loudness and tone. Loss >1 dB on collapse means too much side content.
- FX return widening: Stereoize II at 50% on a mono delay return is cheaper and tighter than a stereo delay plugin.

## Common mistakes
- Widening below 150 Hz. Sub-bass goes out of phase on club systems and phone speakers; the kick loses punch.
- Skipping the mono-compat check. Streaming platforms, Bluetooth speakers, and laptop mono mixes will expose it.
- Stereoize on lead vocals. Decorrelation pushes the lead out of center and softens consonants — narrow it instead.
- Stacking Imager on every channel. Width is a relative game; if everything is +50, nothing sounds wide.
- Treating Stereoize I as transparent. It uses Haas delay and will phase-color the source — fine on synths, wrong on drum buses.

## Engineer associations
Because it's free, attribution is thin compared to paid tools like Waves S1 or Brainworx bx_control. The plugin is widely covered by iZotope's own learn site and writers at Production Expert, who position it as a beginner-to-intermediate tool. It shows up most often in YouTube/Off The Beat-style bedroom hip-hop and lo-fi tutorials as the default free widener. For pro context, the underlying algorithm is the same Imager module found on Ozone-mastered records, so any chain using Ozone touches this code.

## Hip-hop / R&B applications
- 808 / sub bus: Imager, single band, Width -100 below 150 Hz to lock low end mono — critical for trap masters.
- Hat / perc bus: 2 bands, crossover ~3 kHz, top band Width +30 to +50. Hats sit at the edges, ghost snares stay center.
- Background vocals: stereo BV stack widened +20 to +40 on the 1.2 kHz+ band; lead vocal bus left at 0 or pulled to -20 to keep it centered against wide BVs.
- Mono Rhodes or Juno pad in R&B: Stereoize II at 45–55%, no reverb needed for the spread.
- Master chain after Pro-Q + Pro-L: 4-band Imager, lows -100, low-mids 0, mids +5, highs +20. Mono-check before bouncing.
- Ad-lib delays: mono delay return → Stereoize II 60% → sounds like a ping-pong without phase issues.

## Sources
- https://www.izotope.com/en/learn/6-tips-for-using-imager-in-ozone-9.html — iZotope's own use-case guide with Width and Stereoize percentages.
- https://s3.amazonaws.com/izotopedownloads/docs/ozone9/en/imager/index.html — official Ozone 9 Imager manual; Width behavior, Stereoize I/II algorithms, multi-band crossovers.
- https://www.production-expert.com/production-expert-1/free-plugin-izotope-ozone-imager-2 — Production Expert overview of v2 features, Stereoize modes, vectorscopes.
- https://www.masteringthemix.com/blogs/learn/how-to-get-a-wide-stereo-image-when-mastering — frequency-by-frequency width strategy (narrow lows, wide highs) and mono-compat rationale.
- https://bedroomproducersblog.com/2019/12/12/izotope-ozone-imager-v2/ — release notes and Stereoize II description.
