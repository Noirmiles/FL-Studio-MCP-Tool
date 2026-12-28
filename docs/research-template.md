# The research template

One set format for research files, so that any AI can write one and the tool can use all of
it. Search finds every part by its heading, and the **Go-to plugins** lines decide which
plugin the AI reaches for first.

**With your AI connected to FL Studio:** say *"research ... and save it to my notes"* or
*"sort my notes into the research template"*. It gets the template, fills it in, and the
tool checks it before saving.

**With any other AI:** open **FL Tune Support**, click **Your research**, then **Copy template for AI**. Paste it to your AI with the subject. Save
the answer as a `.md` file in `FL Tune Support notes` in your Documents. You can also copy it
from here:

`````markdown
<!--
HOW TO USE THIS
Give this whole file to any AI (Claude, ChatGPT, Gemini...) and say what to look into, or
ask it to sort notes you already have into this shape. Save the answer as a .md file in
"Documents/FL Tune Support notes", or in a folder you imported. FL Tune Support then finds
it by its headings and uses "Go-to plugins" to choose which plugin to reach for.

RULES FOR THE AI
- One file for one subject: an engineer, artist, genre, technique, plugin or song.
- Keep the headings and their order. Leave out a section you found nothing for.
- Replace everything in <angle brackets>. Don't leave any behind.
- Write settings as numbers with units: "80 Hz", "-3 dB", "4:1", "30 ms".
- Say where each claim comes from. Mark a guess or forum talk with (unconfirmed).
- Use your own words. Don't copy interviews or articles.
- "Go-to plugins" and "Avoid" have one job a line, best plugin first, commas between
  plugins, and the reason in brackets at the end:
      - Compressor: CLA-76, CLA-2A (peaks first, then level)
  Name the plugin or the hardware, such as "1176". What the user owns is matched to it.
- Use these jobs:
  EQ, resonance control, compressor, bus glue, multiband dynamics, limiter, clipper, de-esser, vocal chain, level riding, pitch correction, pitch and harmony, vocoder, saturation and distortion, tape, lo-fi, exciter, bass enhancer, reverb, delay, doubler, modulation, stereo width, transient shaper, gate, ducking and rhythm, filter, channel strip, mastering, noise removal, click removal, reverb removal, guitar amp, metering, synthesizer, drums, bass, keys and piano, guitar, sampler
-->
# <Subject>

Topic: <engineer, artist, genre, technique, plugin or song>
Also known as: <other names people search for>
Genres: <rap, R&B, techno>
Checked: <YYYY-MM-DD>

## Summary
<Two or three sentences: what makes this sound what it is.>

## Go-to plugins
- <Job>: <Plugin>, <second choice> (<why, or what for>)

## Avoid
- <Job>: <Plugin or habit> (<why>)

## Chains
### <Lead vocal>
1. <EQ>: <high-pass 80 Hz, cut 3 dB at 300 Hz>
2. <Compressor>: <4:1, attack 5 ms, release 50 ms, 3-6 dB of reduction>

## Settings
| Sound | Job | Setting | Start at | Range | Why |
|---|---|---|---|---|---|
| <Lead vocal> | <Reverb> | <Decay> | <1.8 s> | <1.4-2.2 s> | <space without washing out> |

## Sound and arrangement
- <Tempo, drums, tuning, layers, automation, how sections change.>

## Songs to compare with
- <Artist - Song>: <what to listen for>

## Sources
- <Title, who says it, link>
`````

Notes in any other shape still work: they are searched, and gear they mention counts a
little when choosing a plugin.
