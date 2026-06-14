# Waves Renaissance Compressor

> Two-mode soft-knee compressor with ARC auto-release and a Warm switch — the workhorse "musical" comp for bass, drum bus, and BGV glue.

## What it does
Full-control compressor (threshold, ratio, attack, release, gain) wrapped around two engine choices that change feel without changing your settings. Behavior switches between Opto (slower, program-dependent gain reduction, vintage feel) and Electro (faster, modern VCA-style response). Character switches between Smooth (transparent, no added harmonics) and Warm (adds low-order harmonic content proportional to GR — more grunt as you push it). ARC (Auto Release Control) replaces the Release knob's literal time with a scaling factor while an algorithm chooses the real release per program material — yields higher RMS for a given peak and avoids audible pumping. Soft knee starts ~6 dB before threshold.

## Typical chain position
Bass DI, drum bus, BGV stack, parallel mix bus — places where you want musical glue rather than character attitude. On vocals it tends to sit before a CLA-2A/76 or after R-Vox as a corrective stage. Less common as a lead-vocal character comp (R-Vox/CLA-2A do that better) and not the right choice for snare/kick smacks (use an 1176-style).

## Typical settings ranges
- **Threshold:** -30 to -50 dB available; in practice -18 to -8 dB on bass/BGV; -10 to -4 dB on mix bus.
- **Ratio:** 1.01:1 to 50:1 + downward-expansion below unity. Practical: 2:1 to 3:1 mix bus / drum bus, 3:1 to 4:1 bass, 4:1 to 6:1 vocal corrective.
- **Attack:** 0.5 to 500 ms, default 16 ms. Bass 15-30 ms (let pluck through), drum bus 10-30 ms, mix bus 30 ms, vocals 5-15 ms.
- **Release:** ARC on for sources with varying density (vocals, full mixes); Manual 50-150 ms for bass, 100-250 ms for drum bus.
- **Mode:** Opto = vocals, bass, drum-bus glue; Electro = sidechain pumping, faster sources, transient control.
- **Character:** Smooth = anything with sub-bass already (kick, 808, mix bus); Warm = DI bass, thin BGVs, plucked guitar.
- **Gain:** Auto-makeup tracks threshold — disable when you want to A/B level-matched, enable as a starting point.

## Pro moves
- **Bass glue:** Opto + Smooth, ratio 3:1, threshold for -3 to -5 dB GR, attack 20 ms, ARC on. Holds DI bass under the kick without dulling pluck.
- **DI bass fatten:** Opto + Warm, ratio 4:1, push for -6 dB GR — Warm adds even-order harmonics that thicken the body around 80-200 Hz.
- **Sidechain duck (bass under kick):** Electro + Smooth, ratio 4:1, attack 15 ms, release 30 ms, key from kick. Smooth so you do not pile harmonics into already-busy low end.
- **Drum bus glue:** Opto + Smooth, 2:1, attack 30 ms, ARC on, -2 to -4 dB GR. Lets transients through, binds the kit.
- **BGV stack glue:** Opto + Warm on a bus, 3:1, -4 dB GR, ARC on — pulls layered harmonies into one body.
- **High-RMS master:** ARC on with ratio 1.5:1 to 2:1 at -2 to -3 dB GR — the ARC algorithm specifically targets higher RMS for a given peak.

## Common mistakes
- **Using Warm on bass-heavy material that already has sub** — Warm adds low-order harmonics scaled to GR, so a busy low end gets muddier the harder you push.
- **Treating it like an 1176** — soft knee and Opto release means it will not deliver snare snap or vocal grit. Reach for CLA-76 instead.
- **ARC on tonal sources you want to hear pumping** — ARC kills the rhythmic pump you might want on EDM-style sidechain. Switch to Manual.
- **Default 16 ms attack on bass** — clamps pluck transients. Push to 20-30 ms.
- **Leaving auto-gain on while comparing settings** — masks whether your move actually improved tone.

## Engineer associations
Mike Senior recommends R-Comp in *Mixing Secrets for the Small Studio* as a flexible "do-it-all" comp that covers ground from gentle bus glue to firm control. Waves ships factory presets credited to Michael Brauer (Coldplay), Greg Wells (Dua Lipa), Dave Pensado (Justin Timberlake), and Lu Diaz (Jay-Z, Beyoncé) — the Lu Diaz and Pensado presets target hip-hop/R&B vocal and bus duties.

## Hip-hop / R&B applications
- **808 / sub bass control:** Opto + Smooth, 3:1, attack 25 ms, ARC on, -3 dB GR — tames sustained notes without compressing the initial pluck or smearing sub.
- **Sidechain 808 under kick:** Electro + Smooth, 4:1, attack 15 ms, release 30 ms, keyed from kick — clears space for the kick transient. (Page 31 / "Understanding Audio" cookbook settings.)
- **BGV / adlib bus glue:** Opto + Warm on the adlib bus, 3:1, ARC on, -4 dB GR — locks doubled adlibs together under the lead.
- **Rap mix bus (subtle):** Opto + Smooth, 1.5:1, attack 30 ms, ARC on, -2 dB GR — bus-wide cohesion without dulling 808 punch.
- **R&B vocal correction stage:** before CLA-2A, Electro + Smooth, 4:1, attack 5 ms, ARC on, -3 dB GR — catches peaks the 2A is too slow for, then the 2A adds tone.

## Sources
- [Waves — Renaissance Compressor product page](https://www.waves.com/plugins/renaissance-compressor) — official Opto/Electro and Warm/Smooth framing, ARC overview, factory preset author list.
- [Waves — Renaissance Compressor User Guide (PDF)](https://assets.wavescdn.com/pdf/plugins/renaissance-compressor.pdf) — parameter ranges: threshold -30 to -50 dB, ratio 1.01:1 to 50:1, attack 0.5-500 ms (default 16 ms), ARC vs Manual release behavior, 6 dB soft knee.
- [Understanding Audio — Sidechain Compression Using Waves RCompressor](https://understandingaudio.com/side-chain-compression-using-waves-rcompressor/) — concrete sidechain settings (4:1, 15.8 ms attack, 33.4 ms release, Electro + Smooth) for kick-keyed bass ducking.
- [FOH Magazine — Waves Plugins Part 6: Renaissance Compressor](https://fohonline.com/articles/on-the-digital-edge/waves-plugins-part-6-renaissance-compressor/) — Opto-mode vintage-vibe drum recommendation and source-by-source workflow notes.
