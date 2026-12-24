# Voice guide — expressive American narration

Goal: a trusted US finance narrator with emotion, not a flat script reader and not a cartoon.

## Engines

### Primary: Chatterbox (expressive)

- MIT-licensed, runs locally, emotion exaggeration control.
- Needs a short reference WAV of **your own voice** or a licensed synthetic voice.
- **Never clone a top creator or any real person without clear permission.**
- Install: `pip install chatterbox-tts`
- Render: `python3 tools/render.py --script scripts/example-economics-inflation.yaml --engine chatterbox --reference path/to/your-voice.wav`

### Backup: Kokoro (reliable)

- Apache-2.0 weights, runs locally, no reference clip needed.
- Default: `am_michael` (male, natural tone). Compare `am_adam`, `am_eric`, `am_onyx` samples before switching.
- Install: `pip install kokoro-onnx soundfile` (ONNX build, no PyTorch, works on Python 3.13; model + voices auto-download once, ~136 MB total, then cached)
- Render: `python3 tools/render.py --script scripts/example-economics-inflation.yaml --engine kokoro --voice am_michael`

### Test: silent

- `--engine silent` makes a timing track for layout checks. It is not a publishable voice.

## Emotion direction per line

Each scene has `emotion`, `intensity` (0–1), `pace`, and `pause_after`.

| Moment | Emotion | Intensity | Pace |
|---|---|---:|---|
| Hook | curious / alarmed | 0.70–0.76 | fast |
| Explanation | clear | 0.42–0.50 | normal |
| Build-up | building / concerned | 0.55–0.62 | normal |
| Twist/reveal | reveal / amazed | 0.68–0.74 | slow or normal |
| Warning | serious | 0.50–0.58 | normal |
| Ending question | warm | 0.52–0.58 | normal |

`make_voice.py` maps intensity to Chatterbox exaggeration (about 0.35 calm → 0.85 dramatic). Above roughly 0.8, finance narration usually stops sounding trustworthy.

## Performance tips

- Write numbers the way they should be spoken when possible: "sixty-one thousand eight hundred dollars."
- Short sentences create natural pauses and stronger captions.
- Put the pause **before** the twist: `pause_after: 0.45` on the scene before the reveal.
- Generate 2–3 takes for the hook and keep the cleanest; hooks carry retention.
- Keep music low (about 0.06–0.10 volume) so the voice stays in front.
- Disclose AI narration where the platform asks. Present the voice as the channel narrator, never as a human financial adviser.
