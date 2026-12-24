#!/usr/bin/env python3
"""Generate one narration WAV from a YAML script.

Engines:
  silent    - timing/test track, no downloads (default)
  kokoro    - optional local Kokoro TTS via kokoro-onnx (Apache-2.0 weights,
              no PyTorch, works on Python 3.13); default am_michael (male); samples: am_adam/am_eric/am_onyx
  chatterbox- optional local Chatterbox TTS (MIT) with emotion exaggeration;
              needs --reference with your own or a licensed synthetic voice clip

Never clone a creator or any real person without their clear permission.
"""
from __future__ import annotations

import argparse
import json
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


MAX_PAUSE = 0.35  # cap scripted pauses so pacing stays tight (v2)
LAST_SCENE_TAIL = 0.25  # short tail after final line; video must not outlive voice


def capped_pause(scene: dict, is_last: bool, index: int = 0) -> float:
    # v3 natural pause variation: humans never pause identically; vary
    # deterministically by scene position/intensity within a tight band.
    base = float(scene.get("pause_after", 0.25))
    vary = ((index * 37) % 5 - 2) * 0.035 + (float(scene.get("intensity", 0.5)) - 0.5) * 0.08
    pause = min(max(base + vary, 0.16), MAX_PAUSE)
    return min(pause, LAST_SCENE_TAIL) if is_last else pause


def trim_silence(samples: list[float], threshold: float = 0.008, pad_seconds: float = 0.03) -> list[float]:
    """Trim leading/trailing near-silence TTS engines often add, keeping a small pad."""
    if not samples:
        return samples
    first = next((i for i, s in enumerate(samples) if abs(s) > threshold), None)
    if first is None:
        return samples
    last = len(samples) - 1 - next(i for i, s in enumerate(reversed(samples)) if abs(s) > threshold)
    pad = int(pad_seconds * SAMPLE_RATE)
    return samples[max(0, first - pad): min(len(samples), last + 1 + pad)]


def assemble(segments: list[tuple[dict, list[float]]]) -> tuple[list[float], list[dict]]:
    """Concatenate per-scene speech + capped pauses; return samples and timings."""
    samples: list[float] = []
    timings: list[dict] = []
    for i, (scene, speech) in enumerate(segments):
        start = len(samples) / SAMPLE_RATE
        pause = capped_pause(scene, is_last=i == len(segments) - 1, index=i)
        samples.extend(speech)
        samples.extend(silence(pause))
        timings.append({
            "id": str(scene.get("id", f"scene-{i + 1}")),
            "start_seconds": round(start, 3),
            "speech_seconds": round(len(speech) / SAMPLE_RATE, 3),
            "pause_after": round(pause, 3),
            "seconds": round((len(speech) / SAMPLE_RATE) + pause, 3),
        })
    return samples, timings


def silent_track(scenes: list[dict]) -> tuple[list[float], list[dict]]:
    segments = []
    for scene in scenes:
        seconds = max(0.5, estimate_seconds(scene) - float(scene.get("pause_after", 0.25)))
        # A very quiet timing tone at each scene start helps check sync in editors.
        tone = [0.015 * math.sin(2 * math.pi * 660 * i / SAMPLE_RATE) for i in range(int(0.08 * SAMPLE_RATE))]
        segments.append((scene, tone + silence(max(0.0, seconds - 0.08))))
    return assemble(segments)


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


def kokoro_track(scenes: list[dict], voice: str) -> tuple[list[float], list[dict]]:
    try:
        from kokoro_onnx import Kokoro
    except ImportError as exc:
        raise SystemExit(
            "kokoro-onnx is not installed. Run: pip install kokoro-onnx soundfile"
        ) from exc
    model_path, voices_path = kokoro_model_paths()
    kokoro = Kokoro(str(model_path), str(voices_path))
    segments = []
    for scene in scenes:
        speed = PACE_SPEED.get(str(scene.get("pace", "normal")), 1.0)
        # v3: male voices sound most natural a touch slower than stock pace;
        # rushing is the biggest "AI voice" tell.
        if voice.startswith(("am_", "bm_")):
            speed *= 0.96
        # Small intensity nudge: expressive lines move a touch faster, reveals slow down in script pace.
        speed *= 1 + (float(scene.get("intensity", 0.5)) - 0.5) * 0.06
        audio, sample_rate = kokoro.create(
            pronounce(scene["narration"]), voice=voice, speed=speed, lang="en-us"
        )
        chunks = trim_silence(resample(to_float_list(audio), int(sample_rate)))
        if not chunks:
            raise SystemExit(f"Kokoro produced no audio for scene {scene.get('id')}")
        segments.append((scene, chunks))
    return assemble(segments)


def chatterbox_track(scenes: list[dict], reference: str | None) -> tuple[list[float], list[dict]]:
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
    segments = []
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
        segments.append((scene, trim_silence(to_float_list(audio))))
    return assemble(segments)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True)
    parser.add_argument("--engine", choices=["silent", "kokoro", "chatterbox"], default="silent")
    parser.add_argument("--voice", default="am_michael", help="Kokoro voice (default male am_michael; try am_adam, am_eric, am_onyx)")
    parser.add_argument("--reference", help="Reference WAV for Chatterbox (own/licensed voice only)")
    parser.add_argument("--out", required=True, help="Output WAV path")
    args = parser.parse_args()

    data = yaml.safe_load(Path(args.script).read_text(encoding="utf-8"))
    scenes = data.get("scenes") or []
    if not scenes:
        print("No scenes found in script.", file=sys.stderr)
        return 2

    if args.engine == "silent":
        samples, timings = silent_track(scenes)
    elif args.engine == "kokoro":
        samples, timings = kokoro_track(scenes, args.voice)
    else:
        samples, timings = chatterbox_track(scenes, args.reference)

    out = Path(args.out)
    write_wav(out, samples)
    # Sidecar with ACTUAL per-scene durations so render.py can sync scene
    # lengths to the real voice instead of word-count estimates (v2 fix:
    # estimates left a 6.25s silence tail on the first real render).
    sidecar = out.with_suffix(out.suffix + ".timings.json")
    sidecar.write_text(json.dumps({
        "sample_rate": SAMPLE_RATE,
        "total_seconds": round(len(samples) / SAMPLE_RATE, 3),
        "durations": {t["id"]: t["seconds"] for t in timings},
        "scenes": timings,
    }, indent=2), encoding="utf-8")
    print(f"Wrote {out} ({len(samples) / SAMPLE_RATE:.1f}s, engine={args.engine})")
    print(f"Wrote {sidecar}")
    for t in timings:
        print(f"  {t['id']}: {t['seconds']:.2f}s (speech {t['speech_seconds']:.2f}s + pause {t['pause_after']:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
