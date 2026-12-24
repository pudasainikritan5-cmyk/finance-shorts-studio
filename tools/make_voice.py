#!/usr/bin/env python3
"""Generate one narration WAV from a YAML script.

Engines:
  silent    - timing/test track, no downloads (default)
  kokoro    - optional local Kokoro TTS via kokoro-onnx (Apache-2.0 weights,
              no PyTorch, works on Python 3.13); try af_bella/af_heart/am_michael
  chatterbox- optional local Chatterbox TTS (MIT) with emotion exaggeration;
              needs --reference with your own or a licensed synthetic voice clip

Never clone a creator or any real person without their clear permission.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import struct
import sys
import urllib.request
import wave
from pathlib import Path

import yaml

PACE_WPM = {"slow": 125, "normal": 150, "fast": 175}
PACE_SPEED = {"slow": 0.92, "normal": 1.0, "fast": 1.08}
SAMPLE_RATE = 24000

REPLACEMENTS = [
    (r"\b401\(k\)\b", "four oh one k"),
    (r"\bETF\b", "E T F"),
    (r"\bGDP\b", "G D P"),
    (r"\bCEO\b", "C E O"),
    (r"\bAPR\b", "A P R"),
    (r"\bAI\b", "A I"),
    (r"\bU\.S\.\b", "U S"),
]


def pronounce(text: str) -> str:
    # $61,800 -> 61800 dollars ; 1.9% -> 1.9 percent
    text = re.sub(r"\$([\d,]+(?:\.\d+)?)", lambda m: m.group(1).replace(",", "") + " dollars", text)
    text = re.sub(r"([\d.]+)\s*%", r"\1 percent", text)
    for pattern, replacement in REPLACEMENTS:
        text = re.sub(pattern, replacement, text)
    text = text.replace("—", ", ").replace("–", " to ")
    return re.sub(r"\s+", " ", text).strip()


def estimate_seconds(scene: dict) -> float:
    words = len(str(scene.get("narration", "")).split())
    wpm = PACE_WPM.get(str(scene.get("pace", "normal")), 150)
    intensity = float(scene.get("intensity", 0.5))
    seconds = (words / wpm) * 60 * (1 + max(0.0, intensity - 0.55) * 0.12)
    return max(2.2, seconds + float(scene.get("pause_after", 0.25)))


def write_wav(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(frames)


def silence(seconds: float, sample_rate: int = SAMPLE_RATE) -> list[float]:
    return [0.0] * int(seconds * sample_rate)


def silent_track(scenes: list[dict]) -> list[float]:
    samples: list[float] = []
    for scene in scenes:
        seconds = estimate_seconds(scene)
        # A very quiet timing tone at each scene start helps check sync in editors.
        tone = [0.015 * math.sin(2 * math.pi * 660 * i / SAMPLE_RATE) for i in range(int(0.08 * SAMPLE_RATE))]
        samples.extend(tone)
        samples.extend(silence(max(0.0, seconds - 0.08)))
    return samples


def to_float_list(audio) -> list[float]:
    if hasattr(audio, "detach"):
        audio = audio.detach().cpu().numpy()
    if hasattr(audio, "tolist"):
        audio = audio.tolist()
    # Flatten nested lists from model outputs.
    flat: list[float] = []

    def walk(value):
        if isinstance(value, (list, tuple)):
            for item in value:
                walk(item)
        else:
            flat.append(float(value))

    walk(audio)
    peak = max((abs(x) for x in flat), default=0)
    if peak > 1.0:
        flat = [x / peak for x in flat]
    return flat


KOKORO_MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/kokoro-v1.0.int8.onnx"
)
KOKORO_VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/voices-v1.0.bin"
)


def kokoro_model_paths() -> tuple[Path, Path]:
    """Return (model, voices) paths, downloading them once to a cache dir."""
    cache = Path(os.environ.get(
        "FINANCE_SHORTS_MODEL_CACHE",
        Path.home() / ".cache" / "finance-shorts-studio",
    ))
    cache.mkdir(parents=True, exist_ok=True)
    paths = []
    for url in (KOKORO_MODEL_URL, KOKORO_VOICES_URL):
        dest = cache / url.rsplit("/", 1)[-1]
        if not dest.exists() or dest.stat().st_size < 1_000_000:
            print(f"Downloading {dest.name} (one time, cached in {cache}) ...")
            tmp = dest.with_suffix(dest.suffix + ".part")
            urllib.request.urlretrieve(url, tmp)
            if tmp.stat().st_size < 1_000_000:
                tmp.unlink(missing_ok=True)
                raise SystemExit(f"Download of {dest.name} looks incomplete; check your connection and retry.")
            tmp.replace(dest)
        paths.append(dest)
    return paths[0], paths[1]


def resample(samples: list[float], from_rate: int, to_rate: int = SAMPLE_RATE) -> list[float]:
    if from_rate == to_rate or not samples:
        return samples
    count = int(len(samples) * to_rate / from_rate)
    out = []
    for i in range(count):
        pos = i * from_rate / to_rate
        lo = int(pos)
        hi = min(lo + 1, len(samples) - 1)
        out.append(samples[lo] + (samples[hi] - samples[lo]) * (pos - lo))
    return out


def kokoro_track(scenes: list[dict], voice: str) -> list[float]:
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise SystemExit(
            "kokoro-onnx is not installed. Run: pip install kokoro-onnx soundfile"
        ) from exc
    model_path, voices_path = kokoro_model_paths()
    kokoro = Kokoro(str(model_path), str(voices_path))
    samples: list[float] = []
    for scene in scenes:
        speed = PACE_SPEED.get(str(scene.get("pace", "normal")), 1.0)
        # Small intensity nudge: expressive lines move a touch faster, reveals slow down in script pace.
        speed *= 1 + (float(scene.get("intensity", 0.5)) - 0.5) * 0.06
        audio, sample_rate = kokoro.create(
            pronounce(scene["narration"]), voice=voice, speed=speed, lang="en-us"
        )
        chunks = resample(to_float_list(audio), int(sample_rate))
        if not chunks:
            raise SystemExit(f"Kokoro produced no audio for scene {scene.get('id')}")
        samples.extend(chunks)
        samples.extend(silence(float(scene.get("pause_after", 0.25))))
    return samples


def chatterbox_track(scenes: list[dict], reference: str | None) -> list[float]:
    if not reference:
        raise SystemExit("Chatterbox needs --reference path/to/your-voice.wav (your own or licensed synthetic voice).")
    if not Path(reference).exists():
        raise SystemExit(f"Reference voice file not found: {reference}")
    try:
        import torch
        from chatterbox.tts import ChatterboxTTS
    except ImportError as exc:
        raise SystemExit("Chatterbox is not installed. Run: pip install chatterbox-tts") from exc

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxTTS.from_pretrained(device=device)
    samples: list[float] = []
    for scene in scenes:
        intensity = float(scene.get("intensity", 0.5))
        # Map script intensity 0..1 to a safe exaggeration range.
        exaggeration = 0.35 + intensity * 0.5  # 0.35 calm -> 0.85 dramatic
        cfg_weight = 0.3 if intensity >= 0.65 else 0.5
        audio = model.generate(
            pronounce(scene["narration"]),
            audio_prompt_path=reference,
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
        )
        samples.extend(to_float_list(audio))
        samples.extend(silence(float(scene.get("pause_after", 0.25))))
    return samples


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True)
    parser.add_argument("--engine", choices=["silent", "kokoro", "chatterbox"], default="silent")
    parser.add_argument("--voice", default="af_bella", help="Kokoro voice: af_bella, af_heart or am_michael")
    parser.add_argument("--reference", help="Reference WAV for Chatterbox (own/licensed voice only)")
    parser.add_argument("--out", required=True, help="Output WAV path")
    args = parser.parse_args()

    data = yaml.safe_load(Path(args.script).read_text(encoding="utf-8"))
    scenes = data.get("scenes") or []
    if not scenes:
        print("No scenes found in script.", file=sys.stderr)
        return 2

    if args.engine == "silent":
        samples = silent_track(scenes)
    elif args.engine == "kokoro":
        samples = kokoro_track(scenes, args.voice)
    else:
        samples = chatterbox_track(scenes, args.reference)

    out = Path(args.out)
    write_wav(out, samples)
    print(f"Wrote {out} ({len(samples) / SAMPLE_RATE:.1f}s, engine={args.engine})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
