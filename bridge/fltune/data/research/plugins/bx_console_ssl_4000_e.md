# bx_console SSL 4000 E

> Brainworx emulation of the SSL 4000 E channel strip (gate/expander, VCA comp, 4-band EQ, filters) with TMT randomizing 72 component-tolerance variants for analog-style channel-to-channel variation.

## What it does
Models the full SSL 4000 E input channel: input/THD drive, expander/gate, VCA dynamics, HPF/LPF, 4-band parametric EQ switchable between the "Black" (242) and "Brown" (02) curves, with PRE-DYN routing (EQ before dynamics) and DYN-SC (dynamics side-chained off the EQ/filters). The signature character is a slightly forward midrange, fast VCA grab, and an aggressive E-series EQ that takes hard boosts without smearing. TMT (Tolerance Modeling Technology, US Patent 10,725,727) provides 72 channel variants where modeled component tolerances (0.1-20%) produce subtle frequency, phase and saturation differences per channel — the same trick real consoles get for free from parts drift.

## Typical chain position
First insert on the channel, before any color/saturation plug. Default routing is EQ post-dynamics (classic E-series order); flip PRE-DYN when you need to tame a resonance before the comp grabs it (e.g. a 250 Hz buildup feeding the VCA). DYN-SC + HPF around 100-150 Hz gives kick-respecting bus comp. On stacked vocals or layered drums, instantiate per track and use Random Channel/All so each lane lands on a different TMT number (1-72) — that mimics tracking through a real desk where every channel sounds slightly different.

## Typical settings ranges
- LF shelf/bell: 30-200 Hz, +/-15 dB (Brown) or +/-18 dB (Black)
- LMF parametric: ~200 Hz - 2.5 kHz, +/-15-18 dB, Q ~0.5-3.5
- HMF parametric: ~600 Hz - 7 kHz, +/-15-18 dB, Q ~0.5-3.5
- HF shelf/bell: ~1.5-16 kHz (knob centered at 10 kHz shelf / 8 kHz bell), +/-15-18 dB
- HPF: 18 dB/oct on Black (242), 12 dB/oct on Brown (02), sweep ~20-500 Hz
- LPF: 12 dB/oct, sweep ~3-22 kHz
- Compressor: ratio 1:1 to limit, attack 1-30 ms, release 100 ms - 1.2 s + auto, soft-knee VCA
- Expander/Gate: range and threshold continuous; fast attack, release ~100 ms - 4 s
- TMT: channels 1-72 (channels above 36 are designated as right-side stereo partners)

## Pro moves
1. Stacked vocals: duplicate the plugin on every layer, hit Random Channel/All — each stack gets a unique TMT number, broadening the stereo image without chorus.
2. Black EQ for surgical work (de-honk 800 Hz on a snare top, pull 3 kHz harshness on a rap vocal at Q ~2). Brown EQ for musical broad strokes on bass (+3 dB shelf at 60 Hz, +2 dB LMF bell at 250 Hz with Q 0.7).
3. DYN-SC the comp with HPF at 120 Hz on a drum bus so the kick doesn't trigger pumping on the snare/overheads.
4. PRE-DYN + LMF cut at 300 Hz before the VCA on a muddy 808/bass — comp now reacts to the corrected tone, not the mud.
5. Use THD/V-Gain to push input saturation a few dB on snares for crunch without changing output level.
6. On drum overheads, set HPF 60 Hz (Brown, 12 dB/oct lets some weight through) and HF shelf +2 dB at 10 kHz Black for surgical air.

## Common mistakes
1. Leaving every instance on TMT channel 1 — defeats the entire point of the plugin and creates phase buildup on stacks.
2. Boosting +6 dB on the Black HMF at high Q on vocals — it bites hard; start at +2-3 dB.
3. Forgetting PRE-DYN order: cutting 300 Hz post-comp doesn't stop the comp from pumping on 300 Hz energy.
4. Using the HPF as set-and-forget at 80 Hz — the 18 dB/oct Black slope notches kick fundamentals; A/B against Brown's 12 dB/oct.
5. Maxing THD on every channel — saturation stacks across 40 tracks into mud; pick 4-6 tracks to drive.

## Engineer associations
Tony Maserati cites the E channel for pop/R&B/hip-hop roundness. Just Blaze (Beyonce, Kendrick Lamar), Ryan Hewitt, and Ian Boxill (Prince, Tupac) shipped factory presets with the plugin. Real-desk E-series users whose sound the plug chases: Chris Lord-Alge, Andy Wallace, Michael Brauer, Bob Clearmountain (4000-series era).

## Hip-hop / R&B applications
- Rap lead vocal: TMT channel 7, Brown EQ, HPF 100 Hz (12 dB/oct), LMF -2 dB at 280 Hz Q 1.0, HMF +2 dB at 4 kHz Q 0.7, HF +1.5 dB shelf 10 kHz. Comp ratio 2:1, attack 10 ms, release auto, ~3-4 dB GR.
- Stacked ad-libs (8 layers): same chain template on every layer, Random Channel/All — TMT variance widens the stack without doublers.
- 808/sub bass: Brown EQ, LF shelf +2 dB at 60 Hz, LPF 8 kHz to kill sub-harmonic fizz, comp 4:1 fast attack 1 ms for control.
- Drum bus: Black EQ, HPF 40 Hz (18 dB/oct), HMF +2 dB at 5 kHz for snare crack, DYN-SC HPF 150 Hz so kick doesn't trigger the comp, ratio 2:1, ~2 dB GR.
- R&B background vocals: Brown EQ for smoother top, TMT randomized, gentle 2:1 comp, HF shelf +2 dB at 12 kHz for silk.

## Sources
- https://www.plugin-alliance.com/products/bx_console-ssl-4000-e — official product page, TMT 72-channel spec, EQ/dynamics modes, PRE-DYN/DYN-SC routing.
- https://midi-audio-expert.com/bx-console-ssl-4000-e-eq-curve-analysis/ — measured EQ curve analysis, HPF 18 dB/oct (242) vs 12 dB/oct (02), LPF 12 dB/oct, frequency centers.
- https://www.strongmocha.com/2019/01/05/brainworx-bx_console-ssl-4000-e-an-ssl-console-emulation-by-plugin-alliance-review/ — review of dynamics behavior and TMT workflow.
- https://www.strongmocha.com/2021/08/09/tolerance-modeling-technology-or-tmt-explained-by-dirk-ulrich/ — Dirk Ulrich TMT background, 150+ components, 0.1-20% tolerance ranges.
- https://gearspace.com/board/so-much-gear-so-little-time/49939-ssl-eqs-black-brown-orange.html — Black 242 (+/-18 dB) vs Brown 02 (+/-15 dB) gain ranges and slope differences.
- https://www.production-expert.com/home-page/2017/5/27/plugin-alliance-preview-tolerance-modeling-technology-on-new-bxconsole-e-and-g-plug-ins — TMT preview, 72-channel architecture, stereo pair channel assignment.
- https://www.waves.com/ssl-e-channel-or-g-channel — Tony Maserati quote on E-channel roundness for pop/R&B/hip-hop.
