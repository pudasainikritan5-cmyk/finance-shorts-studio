# Finance Shorts Studio

A free, automated studio for **finance, business and money Shorts** — 45–60 seconds, 1080×1920, mainly for a US audience.

Write one YAML script, and the studio generates animated charts, counters, comparisons, timelines, money-flow diagrams, word-highlighted captions, an expressive American voiceover, a thumbnail, a post caption, and a sources file.

**Categories included:** business stories, personal finance, investing education, economics, money psychology/scams, and money history — one engine, category color presets, shared scene library.

> Education only — not financial advice. No stock picks, no predictions, no fake expert persona. Every number is sourced/dated or clearly labelled as a hypothetical example.

## Quickstart (local computer)

Requirements: Node.js 20+, Python 3.10+.

```bash
npm install
pip install -r requirements.txt

# Fast preview render with silent timing voice (540x960)
python3 tools/render.py --script scripts/example-economics-inflation.yaml --engine silent --scale 0.5

# Full-size render with Kokoro voice (install once: pip install kokoro-onnx soundfile)
python3 tools/render.py --script scripts/example-economics-inflation.yaml --engine kokoro --voice am_michael

# Expressive Chatterbox voice (install once: pip install chatterbox-tts)
python3 tools/render.py --script scripts/example-economics-inflation.yaml --engine chatterbox --reference path/to/your-voice.wav
```

Outputs land in `out/`: MP4, thumbnail JPG, caption TXT, sources TXT.

Preview/edit animations interactively:

```bash
npm run studio
```

## Quickstart (Google Colab, no local install)

Open `notebooks/Render_in_Colab.ipynb` in Colab, choose a script and voice engine, run all cells, approve Google Drive once, and the MP4 + thumbnail + caption are saved to **My Drive → Finance Shorts Videos**. If you decline Drive, the notebook falls back to a browser download.

## Write a new video

1. Copy `scripts/_template.yaml` to `scripts/my-video.yaml`.
2. Set `title`, `category`, and scenes. Aim for 120–165 narration words.
3. Structure: hook (first 3 seconds) → explanation → twist → comment question.
4. Direct the voice per scene with `emotion`, `intensity`, `pace`, `pause_after`.
5. Validate before rendering:

```bash
python3 tools/prepare_video.py --script scripts/my-video.yaml
```

Validation fails if a numeric scene has no `source`/`source_label` and is not marked `hypothetical: true`.

### Scene types

`hook`, `bigNumber`, `barChart`, `lineChart`, `comparison`, `timeline`, `moneyFlow`, `list`, `calculator`, `quote`, `question`.

See the six examples in `scripts/` — one per category — and `docs/style-guide.md`.

## Voice

- **Chatterbox (primary, expressive):** MIT-licensed, local, emotion exaggeration control mapped from each line's `intensity`. Needs a reference WAV of your own or a licensed synthetic voice. Never clone a creator or real person without permission.
- **Kokoro (backup, reliable):** Apache-2.0 weights via kokoro-onnx (no PyTorch, works on Python 3.13; model files auto-download once to a cache folder), local. Default male narrator: `am_michael` (natural pace + EQ/compression chain in render). Alternatives: `am_adam`, `am_eric`, `am_onyx`.
- **Silent:** timing/layout tests only.

Full details: `docs/voice-guide.md`.

## Honest "free and unlimited" limits

- **Software: completely free.** No paid APIs, watermarks, or per-video fees in this pipeline.
- **Cloud compute is not truly unlimited.** Free Colab resources fluctuate and are not guaranteed. GitHub Actions here is a backup/test renderer only; heavy rendering can be restricted. Rendering on your own computer is the only truly unlimited option, limited by your hardware speed.
- **Quality is not automatic.** Templates give top-creator-style motion, charts, captions and pacing, but accuracy and originality come from research and writing. See `docs/fact-check-checklist.md`.
- Public repo = public code and scripts. Never commit secrets, tokens, or private material. Finished MP4s belong in Drive/YouTube, not Git.

## Accuracy rules

- Every number: sourced with name + date, or labelled hypothetical on screen.
- Calculations verified in code/spreadsheet, not mental math.
- Education, not advice: no picks, predictions, or guaranteed returns.
- Disclose AI narration where the platform asks; never pose as a human financial adviser.

## Licenses

- This project's code: MIT (see `LICENSE`).
- Remotion: free for individuals and teams of up to 3 people, including commercial use; larger companies need a Remotion company license.
- Kokoro model weights: Apache-2.0. Chatterbox: MIT.
- Any music/stock assets you add must have a clear free license recorded in your notes; do not commit assets you do not have rights to redistribute.

## Project layout

```text
src/          Remotion compositions, scene types, captions, charts
tools/        prepare_video.py, make_voice.py, render.py
scripts/      YAML video scripts (template + 6 category examples)
notebooks/    Render_in_Colab.ipynb
docs/         fact-check, voice, style, GitHub upload guides
.github/      CI tests + backup render workflow
```
