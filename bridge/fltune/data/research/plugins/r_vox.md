# Waves R-Vox

> Single-knob auto-everything vocal compressor with a built-in downward expander — the fastest path to a usable, leveled rap vocal.

## What it does
Program-dependent vocal compressor/limiter with three controls: Compression, Gate, Output Gain. The Compression fader (0 to about -24 dB) collapses threshold and ratio into one gesture — pulling it down increases GR while ratio and timing internally adapt to the source. Soft knee lets transients "slide" into compression; an output limiter prevents post-makeup clipping. The Gate is a gentle downward expander (not brick-wall) that drops the floor when no vocal is detected and ducks back up instantly — forgiving on breath and consonant tails.

## Typical chain position
First dynamics processor on a lead vocal insert chain — after subtractive corrective EQ and before character compression. Handles broad leveling and noise cleanup so the next compressor (CLA-76, CLA-2A) only adds tone, not chase dynamics. Also works on parallel bus and BGV stacks.

## Typical settings ranges
- **Compression knob:** Rap leads, -3 to -6 dB GR; aggressive/shouted rap, -6 to -9 dB GR; sung R&B, -2 to -4 dB GR. Past -10 dB GR distortion and pumping become audible.
- **Gate threshold:** Bedroom/home rap, -45 to -30 dB (kills hum, preamp hiss); treated room, -55 to -45 dB; off or very low for sung R&B where breaths matter.
- **Output Gain:** Peaks around -6 to -3 dBFS. Since output is limited, pushing gain hard squashes transients independently of Compression — useful as free "color", dangerous as default.
- **Order:** Compression first, then Output, then Gate (gate threshold tracks gain).

## Pro moves
- **Set-and-forget leveler before a character comp:** R-Vox at -4 dB GR feeding a CLA-76 doing -3 to -4 dB GR. R-Vox catches peaks; the 76 adds attitude on a consistent signal.
- **Home-studio noise cleanup:** Gate around -40 dB mutes HVAC and laptop fans between bars without hard-gate chop.
- **Parallel vocal bus:** Aux into R-Vox at -10 to -15 dB GR, Output pushed; blend under dry vocal for thickness.
- **BGV glue:** R-Vox across stacked harmony bus at -3 dB GR locks stacks together.
- **Sub-bass DI:** Transparent leveler for DI bass at -2 to -4 dB GR.

## Common mistakes
- **Cranking past -10 dB GR** to fix a bad take — pumping, dulled transients. Re-track or ride first.
- **Gate too aggressive** (above -25 dB) chops consonant tails and soft phrase starts.
- **Using as the only comp on dynamic R&B** — levels but lacks the tonal character of a 2A or LA-3A.
- **Forgetting output is limited** — pushing Output kills transients you may want later.
- **On transient-heavy material** (drums, plucked acoustic) — auto-timing smears attacks.

## Engineer associations
Mike Senior (*Mixing Secrets for the Small Studio*, Sound on Sound) recommends R-Vox as a defensible default vocal comp for project studios. Damien Lewis (Rihanna, Katy Perry) says he can't imagine a vocal without it. Lu Diaz (Jay-Z, Beyoncé, DJ Khaled) ships R-Vox in his hip-hop vocal preset pack with Waves.

## Hip-hop / R&B applications
- **Rap lead (home-recorded):** R-Vox (Comp -5 dB GR, Gate -40 dB) -> subtractive EQ -> CLA-76 (All-buttons or 4:1, -3 dB GR) -> Pultec-style EQ for air -> CLA-2A for the finish.
- **Aggressive/shouted rap:** R-Vox (-7 dB GR, Gate -35 dB) -> de-esser -> 1176 (-3 dB GR) -> saturation (Decapitator/RBass) for chest.
- **R&B sung lead:** R-Vox (-3 dB GR, gate off) -> CLA-2A (-4 dB GR) -> EQ -> parallel R-Vox bus at -12 dB GR blended ~20%.
- **Adlib/double bus:** Single R-Vox at -4 dB GR across all adlibs to keep them sitting consistently under the lead.

## Sources
- [Waves — Renaissance Vox product page](https://www.waves.com/plugins/renaissance-vox) — official control descriptions, soft-knee and downward-expansion behavior, recommended order of operation.
- [Production Expert — Why R-Vox is my go-to vocal plug-in](https://www.production-expert.com/production-expert-1/why-waves-renaissance-vox-is-my-go-to-plug-in-for-vocal-mixing) — pro endorsement and rationale; Damien Lewis quote.
- [Gearspace — R-Vox ultimate vocal thread (rap/hip-hop forum)](https://gearspace.com/board/rap-hip-hop-engineering-and-production/348979-rvox-learn-here-ultimate-vox-thread-w-screenshot-amp-settings.html) — community settings discussions for rap leads.
- [Waves — 4 Steps to Mixing Hip-Hop Vocals (Lu Diaz)](https://www.waves.com/mixing-hip-hop-vocals) — R-Vox inclusion in a multi-platinum hip-hop vocal preset workflow.
- [Mike Senior — Mixing Secrets for the Small Studio (Routledge)](https://www.routledge.com/Mixing-Secrets-for-the-Small-Studio/Senior/p/book/9781032840451) — small-studio vocal compression methodology referencing R-Vox-style program-dependent comps.
