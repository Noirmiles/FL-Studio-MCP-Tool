# FabFilter Pro-L 2

> The transparent-to-aggressive master bus limiter with proper true-peak metering and 8 selectable algorithms.

## What it does
Pro-L 2 is a true-peak brickwall limiter for final-stage loudness on the master bus. Eight selectable styles, each a different gain-reduction algorithm: **Transparent** (clean, stays out of the way), **Punchy** (slight pumping flavor, good on drums/vocals/bass), **Dynamic** (transient enhancement before limiting), **Allround** (balanced default for mixed material), **Aggressive** (near-clipping for EDM, rock, trap), **Modern** (Pro-L 2 default; near-zero lookahead, stays clean), **Bus** (intentionally non-transparent, glue/squash for drum/sub buses), **Safe** (distortion-free at the cost of loudness). Includes LUFS-I/S/M K-weighted metering, true-peak meter, up to 16x oversampling.

## Typical chain position
Last on the master bus, after any clipper/saturator. Leave **3-6 dB headroom** going in; more than ~6 dB GR means fix the mix or add a clipper upstream. Enable **True Peak limiting** at -1.0 dBTP (or -2.0 dBTP for hot masters) so inter-sample peaks don't clip the streaming codec.

## Typical settings ranges
- **Streaming master (universal)**: -14 LUFS-I, TP -1.0 dBTP, Modern or Allround style, 4x oversampling
- **Apple Music / Apple Digital Masters**: -16 LUFS-I, TP -1.0 dBTP, Safe or Modern style
- **Spotify / YouTube / Tidal / Amazon**: -14 LUFS-I, TP -1.0 dBTP (Spotify advises -2.0 dBTP if delivering louder than -14)
- **Hip-hop / trap competitive master (SoundCloud, club, hot delivery)**: -8 to -6 LUFS-I, TP -1.0 dBTP, Aggressive or Modern style, expect 3-6 dB GR
- **Modern pop / R&B**: -9 to -11 LUFS-I, TP -1.0 dBTP
- **Attack**: 0.01 - 1000 ms; default ~1 ms. Shorter = more clamp on transients, longer = louder but distortion risk
- **Release**: 0.05 - 1000 ms; 50-200 ms typical for hip-hop, faster for dense material
- **Lookahead**: 0 - 20 ms; Modern style runs cleanly near 0 ms; 0.1 ms minimum recommended with 4x oversampling
- **Channel link**: Transient link 50-100% and Release link 50-80% for stable stereo image on master

## Pro moves
- **4x oversampling + True Peak** together: keeps inter-sample peaks within ~0.1 dB of ceiling. 16x is overkill for most material.
- **Modern style as streaming default**; switch to **Aggressive** for rap/trap aggression on 808s without obvious pumping.
- **Watch LUFS-S, not just integrated** — Ian Shepherd's rule of thumb: keep short-term under -9 LUFS-S to avoid the streaming loudness penalty.
- **Bus style on drum/sub buses only**, never on master — it's deliberately non-transparent.
- **Lower channel link** (~50% transient) on wide stereo masters so a hard-panned kick doesn't pull the opposite channel.
- **A/B against Loudness Penalty** (loudnesspenalty.com) before committing — a -6 LUFS hip-hop master gets turned down 6+ dB on Spotify anyway.

## Common mistakes
- **More than 6 dB GR** chasing a LUFS number — distortion and pumping, and the platform normalizes it down regardless.
- **Ceiling at 0.0 dBFS** guarantees codec clipping after MP3/AAC. Stay at -1.0 dBTP minimum.
- **Wrong LUFS target per platform**: -8 LUFS to Apple Music gets normalized down 8 dB and the dynamics are already crushed.
- **Safe style on rap masters** — refuses to distort, can't get loud.
- **Default lookahead on dense low end** — older styles smear 808 transients; switch to Modern.

## Engineer associations
Heavy rotation among modern mastering engineers: **Chris Athens** (Sterling Sound alumnus, six-time Grammy nominee), **Colin Leonard** ("the Phantom," SING Mastering, three-time Grammy winner; Drake, Beyoncé, Travis Scott credits), and **Mike Bozzi** (Bernie Grundman Mastering; Kendrick Lamar's *DAMN.* and *To Pimp a Butterfly*). De facto "transparent brickwall" standard in hip-hop chains alongside Weiss DS1-MK3.

## Hip-hop / R&B applications
**Competitive rap/trap** (SoundCloud, DSP playlists): Aggressive or Modern at -8 to -6 LUFS-I with 3-5 dB GR. Modern handles 808-heavy material without smearing the sub. **R&B / vocal-driven** (SZA, Daniel Caesar territory): Allround or Modern at -10 to -12 LUFS-I preserves vocal dynamics. **808s**: if the sub alone triggers 4+ dB GR, side-chain Pro-MB upstream instead of leaning harder on Pro-L 2. **Drill / Jersey club**: Aggressive style, 30-80 ms release. **Lo-fi / boom-bap**: Allround at -12 to -10 LUFS keeps the dusty character.

## Sources
- https://www.fabfilter.com/help/pro-l/using/overview — Official Pro-L 2 manual (styles, parameters)
- https://www.fabfilter.com/help/pro-l/using/advancedsettings — Algorithm descriptions for all 8 styles
- https://www.fabfilter.com/help/pro-l/using/truepeaklimiting — True peak limiting + oversampling recommendations
- https://www.soundonsound.com/reviews/fabfilter-pro-l-2 — Sound on Sound review (oversampling, TP behavior)
- https://productionadvice.co.uk/spotify-upload-true-peak/ — Ian Shepherd on Spotify TP and -2 dBTP rule
- https://mastering.com/loudness-penalty/ — Loudness Penalty tool and streaming normalization
- https://support.spotify.com/us/artists/article/loudness-normalization/ — Spotify's official -14 LUFS / -1 (-2 if hot) dBTP guidance
- https://www.sageaudio.com/articles/10-things-you-need-to-know-about-the-fabfilter-pro-l2 — Workflow tips (attack/release/lookahead behavior)
