# Valhalla VintageVerb

> 22 algorithmic reverbs and three era-color modes; the default send reverb for modern hip-hop and R&B vocals.

## What it does
VintageVerb is an algorithmic reverb modeled on classic late-1970s/early-1980s digital hardware (Lexicon 224/480, EMT 250, Quantec QRS lineage). It ships 22 modes including Concert Hall, Bright Hall, Plate, Room, Chamber, Random Space, Chorus Space, Ambience, Sanctuary, Dirty Hall, Dirty Plate, Smooth Plate, Smooth Room, Smooth Random, Nonlin, Chaotic Hall/Chamber/Neutral, Cathedral, Palace, Chamber1979, and Hall1984. The three Color modes recolor the entire engine: 1970s gives lo-fi quantization grit and narrow bandwidth, 1980s is gritty but cleaner with more bandwidth, and NOW is full-bandwidth and transparent. Signature character is dense, musical diffusion with built-in chorused modulation that keeps long tails from sounding static or metallic.

## Typical chain position
Almost always used on an aux/send, not as an insert. Place it post-fader, post-compression, post-vocal-EQ so the reverb sees the finished vocal tone. Standard practice: high-pass and de-ess the source before the send, then EQ the return again to carve the tail. Pre-delay on the plugin itself replaces or supplements a slap delay; if you already have a tempo-synced pre-delay plate, set VintageVerb's PreDelay near 0 ms and time the delay externally.

## Typical settings ranges
- **Decay**: 1.2-2.0 s for tight modern rap vocals, 2.0-3.5 s for R&B lead, 3.5-6 s for ambient pads and adlib washes. Engine maxes at 70 s.
- **PreDelay**: 20-40 ms for vocal clarity, 40-80 ms for "behind the beat" depth, 80-120 ms when syncing to an 1/8 or 1/16 note.
- **Mix**: 100% wet on a send; 8-18% wet when used as a vocal insert.
- **Low Cut**: 200-400 Hz on vocal returns (300 Hz is a common default) to keep mud out of the kick/808 zone.
- **High Cut**: 7-10 kHz for plate-on-vocal; 5-7 kHz for darker 1970s/1980s vibe.
- **Size**: 0.6-0.9 of max for plates on vocals; lower (0.3-0.5) on Chaotic Neutral to avoid metallic ring.
- **Mod Rate**: 0.3-1.5 Hz for natural movement; up to 3 Hz for overt chorused tails.
- **Mod Depth**: 1-3 for subtle, 4-7 for lush chorused plate.
- **BassMult**: 0.5-0.8x on vocals to shorten the low tail under a busy 808.

## Pro moves
- Sync PreDelay to tempo: at 90 BPM a 1/16 note = ~83 ms, 1/8 = ~167 ms. Set PreDelay to the 1/16 value so the tail kicks in on a grid subdivision behind the vocal.
- EQ the return, not the plugin's filters alone. A 6-9 dB cut around 400-700 Hz on the aux channel reduces boxiness without crushing the high-cut shelf.
- Mode pairing: Dirty Plate (1980s color) on the lead, Concert Hall (NOW color) on adlibs. The lead stays forward and gritty while the adlibs sit wider and farther back.
- Use Chaotic Hall or Chorus Space at Mod Depth 4-6 for shoegaze/Travis-Scott-style chorused tails on hooks. Keep Decay 3-5 s and pull High Cut to 6 kHz to soften.
- Two-send trick: one short Room/Ambience send (Decay ~0.8 s, PreDelay 0 ms) for body, one long Plate send (Decay 2.5 s, PreDelay 60 ms) for depth. Automate the long send up only on phrase ends.
- Smooth Plate with NOW color and Mod Depth 1-2 produces a clean, expensive R&B vocal tail that doesn't smear consonants.

## Common mistakes
- Skipping the low cut. Without a 200-400 Hz low cut the reverb piles into the 808 region and the mix loses punch.
- Cranking Mix on an insert send. On a bus/aux it should be 100% wet so the dry/wet ratio is controlled by the send level.
- Using the 1970s color expecting Hi-Fi tails. It is intentionally bandwidth-limited and bitcrushed; it will sound dull on already-dark vocals.
- Long Decay with no PreDelay. The tail masks the vocal's onset and pushes the singer behind the beat.
- Maxing Size on Chaotic Neutral. It grows metallic; keep Size moderate and let Decay do the work.

## Engineer associations
Used widely by CLA-adjacent and modern hip-hop mixers, including Jaycen Joshua, Leslie Brathwaite, Mike Dean, and engineers in the Kanye/Travis Scott orbit. Sean Divine, MixedByAli, and a generation of YouTube-era mix engineers list it as a default vocal send. Andrew Scheps has cited Valhalla's reverbs as go-to algorithmic options.

## Hip-hop / R&B applications
- Lead rap vocal: Dirty Plate, 1980s color, Decay 1.6 s, PreDelay 30 ms, Low Cut 300 Hz, High Cut 8 kHz, Size 0.7, Mod 0.5 Hz/2.
- R&B lead: Smooth Plate, NOW color, Decay 2.4 s, PreDelay 45 ms, Low Cut 250 Hz, High Cut 9 kHz, Mod 0.4 Hz/3.
- Adlibs/background stack: Concert Hall, 1980s, Decay 3.5 s, PreDelay 80 ms, Low Cut 400 Hz, High Cut 6 kHz - sits wide and far behind the lead.
- Drum bus glue: Ambience or Room, NOW, Decay 0.6-0.9 s, PreDelay 10 ms, Mix 8-12% on a parallel return - adds cohesion without washing transients.
- Ambient pads/hook texture: Chaotic Hall or Chorus Space, 1970s, Decay 5-7 s, PreDelay 0 ms, Mod 1 Hz/5 - chorused, shimmering wash for the chorus.
- 808/sub: leave dry. Reverb on 808s undermines low-end definition.

## Sources
- https://valhalladsp.com/shop/reverb/valhalla-vintage-verb/ - official product page with feature/mode list.
- https://valhalladsp.com/2023/02/10/valhallavintageverb-the-modes/ - Sean Costello's official rundown of every mode and its hardware lineage.
- https://valhalladsp.com/2023/12/13/valhallavintageverb-4-0-0-new-reverb-modes-chamber1979-and-hall1984/ - 4.0 update notes covering Chamber1979 and Hall1984 modes.
- https://valhalladsp.com/2019/08/14/valhallavintageverb-2-0-2-chaotic-neutral/ - Chaotic Neutral mode design notes and Size guidance.
- https://www.musicradar.com/reviews/tech/valhalladsp-vintageverb-574692 - MusicRadar review covering color modes and CPU footprint.
- https://blog.faderpro.com/plugins/how-to-use-valhalla-reverb/ - parameter overview including Decay, PreDelay, BassMult, damping.
- https://www.loopmasters.com/articles/4273-ValhallaDSP-Reverbs-Quick-Start-Guide - quick-start parameter reference.
