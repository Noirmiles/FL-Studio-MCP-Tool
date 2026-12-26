# Little AlterBoy

> Monophonic pitch, formant and hard-tune box with Decapitator drive baked in.

## What it does
Soundtoys' monophonic vocal alterer. Three pitch modes (Transpose, Quantize, Robot), an independent Formant shifter, a Decapitator-derived tube Drive, and a Mix knob. Character is the smear of the formant engine plus the upper-mid bite of Drive - it stamps a recognisable "Soundtoys hard-tune" tone rather than disappearing. Accepts MIDI, so the Robot/Quantize pitch target can be played from a clip for vocoder-style topline rewriting.

## Typical chain position
Insert on the lead or the ad-lib bus, early - before subtractive EQ and before the main comp - so the formant and Drive artifacts are what the comp reacts to. Common: clip-gain / de-ess -> Little AlterBoy -> 1176-style fast comp -> EQ -> reverb send. Or parallel: a "hard-tune" aux fed from the dry lead, Mix 100%, blended underneath. Avoid placing it after reverb or stereo widening - it is mono-in and the pitch tracker confuses on washy material.

## Typical settings ranges
- Transpose pitch: -12 to +12 st; use exactly +12 / -12 for octave doubles.
- Quantize: scale = song key; Pitch 0 st for hard-tune lead, +/-1 to +/-2 st for stylised "off-key" ad-libs.
- Robot: locked to C4 by default; offset with Pitch knob to the song root.
- Formant: subtle +/- 1 to +/- 3 st (~10-25%); gender-flip / chipmunk +/- 4 to +/- 8 st; alien beyond +/- 8.
- Drive: 0-3 warmth/presence, 4-6 the "Travis" pitched-up scream, 7-10 destroyed ad-libs and beat-drop shouts.
- Mix: 100% on lead in Quantize for full hard-tune; 30-50% to layer a formant double under the dry; 100% on parallel sends.
- MIDI: C3 = 0 offset; play targets from a clip to drive Robot/Quantize.

## Pro moves
- Octave-stacked doubles ("gold chain"): two buses, Transpose +12 st / Formant +3 st (~+25%) and -12 st / -3 st. Pan 45 L/R, Drive 4-6 high / 2-3 low.
- MIDI-driven topline: Robot, Mix 100%, draw the melody you wish the rapper had sung into a MIDI clip routed to AlterBoy - turns a spoken ad-lib into a tonal hook.
- Formant-only thickening: Transpose 0 st, Formant -2 to -3 st, Mix 40%. Adds chest weight without changing pitch - cheap SM7-style body on a thin take.
- Parallel grit bus: aux, Quantize, Pitch 0, Drive 7-8, Mix 100%, HPF 300 Hz, blend -10 to -6 dB under the dry.
- Pitched-down hook: print at -5 to -7 st, Formant -4 st, Drive 3 for the Travis "darkened hook" feel. Comp after, not before.

## Common mistakes
- Feeding polyphonic material (chord stacks, mix bus) - pitch tracker glitches; monophonic by design.
- Leaving Drive at 0 - the Decapitator stage is most of the character.
- Using Quantize as a transparent tuner. It is a hard-tune effect; reach for Melodyne or Auto-Tune Pro for invisible correction.
- Placing it after reverb or stereo chorus - tracking smears and formant artifacts get worse.
- Pushing Formant past +/- 6 st on a lead "for warmth" - crosses into cartoon territory; keep extreme moves on doubles, ad-libs, or sends.

## Engineer associations
Justin Vernon / Chris Messina (Bon Iver, 22, A Million-era) - Messina's vocal chains pair formant and pitch-quantising plugins with the Eventide H8000; Little AlterBoy is widely cited in that lineage. Travis Scott camp (Mike Dean adjacent) - the +/-12 octave double with Drive is canonical in the Astroworld sound. Kanye West late-2010s sessions used it alongside Auto-Tune for ad-libs. Jack Antonoff has referenced Soundtoys voice processors for formant moves on Lana Del Rey and Taylor Swift backgrounds.

## Hip-hop / R&B applications
- Lead hard-tune: Quantize, key set, Pitch 0, Drive 4-5, Formant 0, Mix 100%. Comp after.
- Octave ad-libs: two buses, Transpose +12 / -12, Formant +3 / -3, Drive 5 / 3, pan 45 L/R, Mix 100%, sidechain-duck under the lead.
- "Demon" ad-lib: Transpose -7 st, Formant -6 st, Drive 8, Mix 100%, slap delay 1/8 dotted.
- Pitched-down hook (Travis-style): Transpose -5 st, Formant -4 st, Drive 3, Mix 100%, printed.
- Robot harmony: Robot mode, MIDI clip with a 3-note harmony above the lead, Mix 100%, blend -8 dB under dry.
- R&B BV stack: three copies, Transpose 0 / +0.3 / -0.3 st (Shift-drag for non-quantised), Formant +2 / 0 / -2 st, Mix 60%, light verb after.

## Sources
- https://www.soundtoys.com/product/little-alterboy/ - official product page, modes and Drive/Mix overview.
- https://www.soundtoys.com/wp-content/uploads/Little-AlterBoy-Manual.pdf - official user guide.
- https://unison.audio/the-gold-chain/ - Travis Scott chain: +/-12 st doubles, ~25% formant offset, Drive amounts.
- https://blog.faderpro.com/plugins/soundtoys-little-alterboy/ - modes, MIDI C3 reference, insert-first chain placement.
- https://www.sweetwater.com/insync/how-to-control-soundtoys-little-alterboy-via-midi/ - MIDI control walkthrough.
- https://www.whippedcreamsounds.com/little-alterboy-review/ - parallel-bus, piano texture, Mix 50% blend.
- https://www.wmagazine.com/story/the-engineer-behind-bon-ivers-22-a-million-clears-up-any-confusion-about-its-high-tech-sound - Messina/Vernon context.
