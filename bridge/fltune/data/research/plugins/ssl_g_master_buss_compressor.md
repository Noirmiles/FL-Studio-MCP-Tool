# Waves SSL G-Master Buss Compressor

> The VCA glue compressor — bolt it on the 2-bus, dial 1-2dB GR, mix gets tighter.

## What it does
Waves' emulation of the stereo bus compressor from the SSL 4000 G console — a quad-VCA design that has lived on the right side of nearly every pop, rock, and hip-hop mix since the late 80s. Its signature move is "glue": a subtle forward push and side-to-side tightening that makes disparate elements (drums, bass, keys, vocal stack) feel like they were tracked in one room. It is fast, punchy, and slightly aggressive — not transparent like an SSL-style FET or a mastering-grade VCA. Hit it harder and it pumps in a musical way; back it off and it just locks the mix together.

## Typical chain position
- **Insert on the master/2-bus**, last or second-to-last (before a final limiter, after any tonal EQ or saturation). This is the canonical use.
- **Insert on the drum bus**, after EQ, before parallel saturation. Pumps the kit forward.
- **Insert on a stem bus** (instrumental sum, vocal sum) for cohesion before they hit the 2-bus.
- Not a send/parallel comp by default — for parallel "crush," use a FET (1176/CLA-76). The SSL G does its job in series.

## Typical settings ranges
- **Threshold:** -15 to +15 dB continuous. Set by ear to land target GR.
- **Make-Up:** -5 to +15 dB. Match bypassed loudness so you A/B honestly.
- **Attack (stepped):** 0.1 / 0.3 / 1 / 3 / **10** / 30 ms. 10ms and 30ms preserve transient snap; 0.1/0.3 clamp peaks and pump.
- **Release (stepped):** 0.1 / 0.3 / 0.6 / 1.2 s or **Auto**. Auto times the release to program peak length — the safe default on a full mix.
- **Ratio (stepped):** 2:1 / **4:1** / 10:1.
- **Mix bus glue starting point:** Ratio 2:1, Attack 10–30 ms, Release Auto, threshold for 1–2 dB GR on loud sections.
- **Classic CLA mix bus recipe:** Ratio 4:1, Attack 10 ms, Release Auto, 2–4 dB GR on peaks.
- **Drum bus pump:** Ratio 4:1, Attack 3–10 ms, Release 0.1–0.3 s, 3–6 dB GR.
- **Aggressive hip-hop pump:** Ratio 10:1, Attack 1–3 ms, Release 0.1 s, 4–8 dB GR — intentional movement.

## Pro moves
- **Set release first, then attack.** Tap with the snare/kick; release should let the needle fully recover before the next hit at tempo. If it can't, switch to Auto.
- **Use 10ms attack as the default** on the 2-bus. It's slow enough to let kick/snare transients through but fast enough to grab the body.
- **Stack two stages light.** 1 dB GR on a drum bus + 1 dB GR on the 2-bus glues better than 3 dB on either alone, with less pumping.
- **Push the threshold during chorus.** Automate threshold down 1–2 dB into the drop — it sounds like the mix leans in, not like louder volume.
- **Sidechain trick (when paired with a high-pass on the detector chain via host routing):** filter the kick out of the detector so the bottom doesn't trigger pumping. The Waves G does not have a built-in SC HPF — route externally if needed.
- **Auto-release on full mixes, fixed release on stems.** Auto is designed around full program material; on a drum bus a fixed 0.3 s often grooves better.

## Common mistakes
- **Chasing big GR numbers.** Past 3–4 dB on the 2-bus it stops being glue and starts being a sound — usually a bad one.
- **Fast attack on the master.** 0.1/0.3 ms eats snare transients and makes the mix sound smaller, not bigger.
- **Make-up gain that cheats the A/B.** Louder always sounds better for 5 seconds. Match bypassed loudness before deciding.
- **Putting it after the limiter.** Always before the brickwall.
- **Treating it as a tone shaper.** It's a dynamics tool. If you want SSL color, that's the console/channel strip, not the bus comp.

## Engineer associations
- **Chris Lord-Alge** — the textbook SSL bus comp user. 4:1, 10ms attack, Auto release, 2–4 dB GR is the recipe attributed to him across forum lore and Waves marketing.
- **Michael Brauer** — uses bus compression heavily on his multi-comp parallel chains.
- **Tony Maserati, Serban Ghenea, Manny Marroquin** — all run SSL-style bus compression (hardware or plugin) on pop/R&B/hip-hop 2-buses, generally light (1–2 dB GR).
- **Mike Senior (Mixing Secrets for the Small Studio)** — recommends VCA bus comps like the SSL G for glue but warns small-studio mixers to keep GR under 2 dB unless they know what they want.

## Hip-hop / R&B applications
- **2-bus glue (modern trap/R&B):** 2:1, 10 ms, Auto, 1–2 dB GR. Last insert before a Pro-L 2 or L2. Doesn't fight the limiter, just tightens the stereo image and the low-mid pocket.
- **Drum bus on a sampled boom-bap kit:** 4:1, 10 ms, 0.3 s release, 3–4 dB GR. Snaps the kick and snare together, glues the sample to the programmed hats.
- **808 + kick sub-bus:** Skip — the SSL G is wrong for sub material. Use it on the drum bus *above* the 808/kick, not on the low end itself.
- **Vocal stack bus (lead doubles + ad-libs):** 2:1, 10 ms, Auto, 1–2 dB GR after de-essing and EQ. Locks the stack together before it hits the 2-bus.
- **"CLA-style" rock-leaning hip-hop master:** 4:1, 10 ms, Auto, 3–4 dB GR with output matched. Audibly compressed, energetic, classic.

## Sources
- https://www.waves.com/plugins/ssl-g-master-buss-compressor — Waves product page (tagline, positioning as "glue").
- https://assets.wavescdn.com/pdf/plugins/ssl-g-master-buss-compressor.pdf — official Waves manual (parameter ranges).
- https://archive.org/stream/SSL_Comp_owners_manual/SSL_Comp_owners_manual_djvu.txt — readable Waves manual text (Threshold -15/+15 dB, Make-Up -5/+15 dB, Attack/Release/Ratio values, Auto-release behavior).
- https://gearspace.com/board/so-much-gear-so-little-time/74717-lord-algee-settings-ssl-plugs.html — Gearspace thread on CLA's SSL plugin settings (4:1, slow-ish attack, Auto release).
- https://www.musicguymixing.com/bus-compression/ — bus compression best-practices (2:1, 3–10 ms attack, Auto release, 1–2 dB GR on master).
- https://recordmixandmaster.com/2025-10-the-magic-of-the-ssl-g-series-bus-compressor — concrete mix bus and hip-hop/R&B settings (4:1, 10–30 ms, Auto, 2–4 dB; aggressive 4:1–10:1, 3 ms, 0.1–0.3 s, 4–8 dB GR pump).
