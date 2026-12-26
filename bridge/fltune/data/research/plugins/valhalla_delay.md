# Valhalla Delay

> Seven-mode delay covering tape, BBD, digital, and pitch territory in one panel.

## What it does
Valhalla Delay is a multi-algorithm delay built around six core mode families: Tape (RE-201/Space Echo-style with noise, wow/flutter, and splice artifacts), HiFi (a cleaner full-bandwidth tape variant), BBD (bucket-brigade chip emulation with bandwidth loss in the feedback path), Digital (crunchy early-80s rack delay character with bit-depth artifacts), Ghost (HiFi echo plus frequency-shift and reverb-like diffusion for enharmonic, metallic decays), and Pitch / RevPitch (lo-fi pitch-shifted and granular reverse repeats). Each mode runs in one of five delay styles: Single (one delay summed mono with a Spread control), Dual (independent L/R times), Ratio (L time times a percentage for R, where 61.8% yields golden-ratio polyrhythms), Ping-Pong (taps bouncing hard L/R), and Quad (four independent taps A-D with selectable feedback source). An Era switch (Past/Present/Future) reskins each mode with three coloration variants.

## Typical chain position
Run it on a send/aux 95% of the time so the wet repeats sit in their own space and can be EQ'd, ducked, and reverb'd independently of the dry vocal. Insert it directly only for committed effects: slapback locked to the source, Haas-style stereo widening on a doubled hook, or a fully wet print to a new track for re-arrangement. For sends, set Mix to 100% wet and ride the send level.

## Typical settings ranges
- Delay time: 1/8 dotted (around 250-450 ms at 85-140 BPM) for vocal throws, 1/4 for spacious hooks, 80-120 ms for slapback, 8-25 ms for Haas widening
- Feedback: 15-30% for slapback, 30-45% for throws, 45-65% for dub washes, 100%+ is self-oscillation territory
- Mix: 15-30% on insert, 100% on a send
- Age: 20-40% for subtle vintage flavor, 60-80% for crusty Space Echo / BBD grit
- Drive: 1-4 dB for warmth, 6-10 dB for visible saturation on the repeats
- EQ Low (high-pass in feedback path): 200-400 Hz to keep low end out of the wash
- EQ High (low-pass in feedback path): 4-8 kHz for darkening repeats, 2-3 kHz for true dub fade
- Mod Rate: 0.3-1.5 Hz for tape wow, 2-6 Hz for chorus-y BBD shimmer
- Mod Depth: 10-25% subtle, 40-60% for obvious pitch wobble
- Diffusion Amount: 0-20% for clean repeats, 40-70% for ambient smear, 90%+ to blur into reverb

## Pro moves
- Dotted 1/8 throw on the last word of a bar: send only on that syllable, 40-50% feedback, HiFi mode, EQ High around 5 kHz so the tail doesn't compete with the next line.
- Slapback at 90-110 ms in Tape mode, 0% feedback, Mix around 18-22% on insert, Drive 3-4 dB - the classic doubled-vocal thickness without an actual double.
- Use the built-in ducking knob (1-knob, follows input level) at 30-50% so repeats only bloom in the gaps between phrases instead of fighting the dry vocal.
- Aggressively filter the feedback path: EQ Low at 300 Hz and EQ High at 3-4 kHz keeps a long 1/4 delay from muddying the mix even at 60% feedback.
- Pitch mode with Shift set to +7 or +12 semitones, Detune around 8-15 cents, low feedback - instant harmony-tail on adlibs.
- Ghost mode with FreqShift at 5-12 Hz, Diffusion 60-80%, long 1/4-note delay - turns a stab or "yeah" into an enharmonic drone bed under a hook.

## Common mistakes
- Running it as an insert at 100% wet on the lead vocal so the dry signal disappears; commit on a send instead.
- Leaving the feedback path full-range, which produces a low-mid buildup that fights kick and bass.
- Stacking heavy Age and Drive on a long delay - the repeats start louder than the source and clip the bus.
- Dotted 1/8 in Ping-Pong on a centered mono vocal - the wide bounce can feel disconnected from the take; use Dual or Ratio with modest Spread instead.
- Modulating Tape mode hard on a tuned vocal - wow/flutter at 50%+ depth detunes the repeats audibly.

## Engineer associations
Jesse Ray Ernster has named it for vocal delay work (cited in his Sound on Sound interview around the Doja Cat "Time Flies" session). BTS engineer Pdogg has publicly called it his go-to delay. Mike Shinoda used it on-stream for trip-hop-style production. Beyond names, the plugin is a near-default on tech-leaning indie and electronic records and is widely deployed across modern hip-hop and R&B mix templates.

## Hip-hop / R&B applications
- Lead vocal throw: send to Valhalla Delay, HiFi mode, 1/8 dotted, Feedback 40%, EQ Low 300 Hz, EQ High 5 kHz, Ducking 40%. Automate send up 6-9 dB on the final word of each bar.
- Hook slapback: insert, Tape mode, 95 ms, Feedback 0%, Mix 20%, Drive 3 dB, Era Past. Glues a doubled chorus without phase issues.
- Adlib dub throw: Ping-Pong, 1/4 note, Feedback 55%, Diffusion 30%, EQ High 3.5 kHz - repeats drift behind the main vocal and fade dark.
- Pitched adlib bed: send, Pitch mode, Shift +12, Detune 12 cents, Feedback 25%, Mix 100% - chipmunk-tail under "yeahs."
- 808 / snare throw: send only on the last hit of a fill, Digital mode, 1/8 triplet, Feedback 35%, EQ Low 150 Hz, Drive 5 dB for a crunchy tail into the drop.
- Trap hi-hat stutter: Quad style, taps A-D at 1/16, 1/8, 1/8 dotted, 1/4, Feedback 20%, narrow Spread.

## Sources
- https://valhalladsp.com/2019/04/16/valhalladelay-the-controls/ - Official control reference, ranges and behavior for every knob.
- https://valhalladsp.com/2019/04/16/introducing-valhalladelay/ - Sean Costello's mode-by-mode description of the algorithms.
- https://www.soundonsound.com/reviews/valhalla-delay - Sam Inglis review covering modes, styles, and sonic verdict.
- https://tapeop.com/reviews/gear/132/valhalladelay-plug-in - Tape Op review with co-designer commentary.
- https://www.musicradar.com/reviews/valhalladsp-valhalladelay - MusicRadar review summarizing usability and character.
- https://gearspace.com/board/rap-hip-hop-engineering-and-production/1408016-vocal-slap-back-delay.html - Engineer thread on hip-hop slapback time ranges.
