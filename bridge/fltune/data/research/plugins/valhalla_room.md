# Valhalla Room

> Clean, psychoacoustic room/chamber/hall reverb tuned for natural space without vintage coloration.

## What it does
Valhalla Room is a true-stereo algorithmic reverb built around twelve algorithms split between standard modes (Medium Room, Large Room, Bright Room, Large Chamber, Dark Room, Dark Chamber, Dark Space, Dense Room) and the "Dark" sci-fi spaces (Nostromo, Narcissus, Sulaco, LV-426). Unlike VintageVerb, which models specific 70s/80s/90s digital hardware with deliberate sample-rate and bit-depth coloration across three Color modes, Room is uncolored and psychoacoustic: it uses dual reverb processors (Early + Late) to render idealized spatial cues rather than emulating a specific box. The result is a cleaner, more transparent tail that sits behind a source instead of stamping a character onto it. Decay ranges from 0.1 to 100 seconds. Where VintageVerb says "1979 Lexington plate," Room says "the room I wish my drums were tracked in."

## Typical chain position
Almost always a send/aux, rarely an insert. Pre-EQ the reverb return (low-cut around 200-400 Hz, high-cut 6-9 kHz) so the tail doesn't muddy or hiss. For drums and vocals it pairs well with a longer plate or hall on a separate send: Room handles the close-mic ambience that makes sources sit "in" a space, while a Plate or Hall send handles the long, audible tail. Short Room decays (0.3-1.0 s) act as a glue/depth layer; you feel it more than hear it. On busses, insert use is acceptable at very low Mix (5-15%) for parallel ambience.

## Typical settings ranges
- Decay: 0.3-1.2 s (drum room), 1.0-2.0 s (vocal body), 2-4 s (lush vocal hall)
- Pre-Delay: 15-30 ms (drum ambience), 30-60 ms (vocal close room), 60-120 ms (push tail behind a lead)
- Mix: 100% on a send; 10-25% on an insert
- Size (Late Size): 0.5 or less for high initial echo density (small/medium rooms); 0.7-1.0 for chamber/hall
- High Cut: 5,000 Hz for dark/realistic rooms; 6,000-9,000 Hz for brighter spaces
- Low Cut: 200-400 Hz on vocal/drum sends to keep low end clear
- Mod Rate: 0.25-0.5 Hz for warmth; 1-2 Hz for chorused "string ensemble" character
- Mod Depth: 0.0 for realistic small spaces; raise gently for larger halls to avoid metallic ringing
- Early Size: 10-30 ms for natural early reflections; 50-100 ms for compressed/gated effects
- Depth (Early/Late mix): ~50% as a starting point; lower for tight close-mic feel, higher for tail-dominant

## Pro moves
- Snare body room: Large Room mode, 0.6-0.9 s decay, 20 ms pre-delay, High Cut 7 kHz, Depth ~40%. Gives the snare weight without an audible tail.
- Drum bus room: Large Chamber, 1.0-1.2 s decay, 25-30 ms pre-delay, Mix 12-18% inserted on the bus. Glues kit elements as if tracked in one space.
- Parallel rooms (Sean Costello trick): two sends, one Medium Room at ~0.5 s and one Large Room at ~1.2 s, both 100% wet. Blend per section.
- Vocal close room before plate: Medium Room, 0.8 s decay, 40 ms pre-delay, High Cut 8 kHz. Run into a longer Plate/Hall send for depth without smear.
- Kill metallic tails on bright sources by leaving Early/Late Mod Depth at 0.0 and lowering Late Size below 0.5 - Mod Depth is what causes the chorused ringing on cymbals.
- Gated-style "compressed" ambience: push Early Size to 50-100 ms with low Decay (~0.4 s) for an 80s drum-room slam.

## Common mistakes
- Cranking Mod Depth on small rooms - sounds chorused and fake. Keep it at 0 for realism.
- Leaving the high-cut wide open above 12 kHz on dark sources - real rooms are darker than you think; 5-7 kHz is normal.
- Using Room as the "big" reverb. It's designed for short-to-medium spaces; reach for Plate, Hall, or VintageVerb when you need 3+ seconds of audible tail.
- No pre-delay on vocals - the tail collides with the dry signal and clouds intelligibility. 30-60 ms is the floor.
- Treating it like VintageVerb. Room won't give you 80s digital character or lo-fi vibe; that's VintageVerb's job.

## Engineer associations
Sean Costello (Valhalla DSP founder, ex-Eventide) is the source author and his blog posts define the canonical use cases. CLA (Chris Lord-Alge), Andrew Scheps, and a wide swath of modern mix engineers cite ValhallaRoom as a default "invisible" room send. In hip-hop/R&B circles it's near-universal as a drum-glue send because it's cheap, transparent, and CPU-light.

## Hip-hop / R&B applications
- 808/kick: skip Room. Use a plate or skip reverb entirely.
- Snare body: Large Room, 0.7 s decay, 18 ms pre-delay, High Cut 6.5 kHz, Mix 100% on send, return at -18 to -14 dB.
- Drum bus glue: Large Chamber, 1.0 s decay, 25 ms pre-delay, Mod Depth 0, return at -22 dB under the kit.
- Rap vocal close room (before delay/plate): Medium Room, 0.8 s decay, 35 ms pre-delay, Low Cut 300 Hz, High Cut 7 kHz. Sit it under -20 dB - it should add weight, not space.
- R&B lead vocal body layer: Large Room, 1.2-1.6 s decay, 50 ms pre-delay, Depth 60%, High Cut 8 kHz. Feed a separate Plate send for the audible tail.
- Background vocals/ad-libs: Large Chamber, 1.5 s decay, 40 ms pre-delay, Mod Depth 0.1-0.2 for subtle width.

## Sources
- https://valhalladsp.com/shop/reverb/valhalla-room/ - official algorithm list (Medium/Large Room, Large Chamber, Dark modes, Nostromo/Narcissus/Sulaco/LV-426) and 0.1-100 s decay spec.
- https://valhalladsp.com/2011/05/23/valhallaroom-tips-and-tricks-short-drum-rooms/ - Sean Costello's drum-room settings: 0.3-1 s decay, 15-30 ms pre-delay, 5 kHz high cut, Mod Depth 0.
- https://valhalladsp.com/2011/05/18/valhallaroom-the-early-controls/ - Early Size 10-50 ms guidance, gated effects above 100 ms, Mod Rate 0.25-2 Hz character notes.
- https://producerhive.com/buyer-guides/vst/valhalla-vintageverb-vs-valhalla-room/ - Room vs VintageVerb architecture: dual Early/Late processors vs single, psychoacoustic vs era-coloration.
- https://www.ekmixmaster.com/how-to-use-valhalla-room-tutorial-tutorial-ekmixmaster.html - vocal recipes: 1-2 s intimate, 2-4 s lush hall, Depth 20-30% intimate vs max for lush.
