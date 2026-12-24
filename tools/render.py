#!/usr/bin/env python3
"""Render one Short: prepare -> voice -> Remotion MP4 + thumbnail.

v2: scene durations are synced to the ACTUAL generated voice (timings sidecar
from make_voice.py), the final MP4 is loudness-normalized to YouTube's
-14 LUFS with ffmpeg loudnorm (video stream copied, not re-encoded), and a
quiet procedural music bed + transition whooshes are mixed under the voice.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
MIN_SCENE_SECONDS = 1.2


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70] or "finance-short"


def sync_durations_to_voice(props: dict, timings_path: Path) -> float | None:
    """Set each scene's durationInFrames from actual voice timings.

    Returns total voice seconds, or None if no usable sidecar (estimates kept).
    """
    if not timings_path.exists():
        print(f"WARNING: no timings sidecar at {timings_path}; keeping estimated durations.")
        return None
    try:
        data = json.loads(timings_path.read_text(encoding="utf-8"))
        durations = data["durations"]
        total = 0.0
        for scene in props["scenes"]:
            seconds = float(durations[scene["id"]])
            seconds = max(MIN_SCENE_SECONDS, seconds)
            scene["durationInFrames"] = int(round(seconds * FPS))
            total += seconds
        print(f"Synced {len(props['scenes'])} scenes to actual voice: {total:.2f}s total")
        return total
    except Exception as exc:  # never break the pipeline over sync metadata
        print(f"WARNING: could not apply voice timings ({exc}); keeping estimates.")
        return None


def make_music_bed(path: Path, total_seconds: float, scene_starts: list[float]) -> None:
    """Procedural royalty-free bed: soft minor-key pad + pulse + whooshes.

    Generated with stdlib only, very quiet (peak ~-26 dBFS) so it sits under
    the voice. No samples, no licensing concerns.
    """
    sr = 24000
    n = int(total_seconds * sr)
    # Am - F - C - G pad, one chord every 4 seconds, slow attack/release.
    chords = [(110.0, 164.81, 261.63), (87.31, 130.81, 220.0),
              (130.81, 196.0, 261.63), (98.0, 146.83, 246.94)]
    rng = random.Random(42)
    whoosh_at = [s for s in scene_starts if s > 0.5]
    samples = [0.0] * n
    for i in range(n):
        t = i / sr
        chord = chords[int(t // 4) % len(chords)]
        fade = min(1.0, t / 1.5, max(0.0, (total_seconds - t) / 1.5))
        pad = sum(math.sin(2 * math.pi * f * t) for f in chord) / len(chord)
        pad += 0.4 * math.sin(2 * math.pi * chord[0] * 2 * t)
        # Gentle 2 Hz pulse so the bed feels alive without distracting.
        pulse = 0.25 * (0.5 + 0.5 * math.sin(2 * math.pi * 2 * t)) * math.sin(2 * math.pi * chord[0] * t)
        samples[i] = 0.045 * fade * (pad + pulse)
    # Soft filtered-noise whoosh at each scene change (0.35s, peak ~-30 dBFS).
    for start in whoosh_at:
        base = int((start - 0.12) * sr)
        length = int(0.35 * sr)
        prev = 0.0
        for j in range(length):
            idx = base + j
            if 0 <= idx < n:
                env = math.sin(math.pi * j / length) ** 2
                noise = rng.uniform(-1, 1)
                prev = prev + 0.18 * (noise - prev)  # crude low-pass
                samples[idx] += 0.05 * env * prev
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(frames)


def loudnorm_and_mix(mp4: Path, music: Path | None, normalize: bool = True) -> None:
    """Two-pass loudnorm to -14 LUFS; mix music bed; copy video stream."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("WARNING: ffmpeg not found; skipping loudness normalization (audio may be quiet).")
        return
    # v3 natural-voice chain: rumble cut, warmth + presence EQ, gentle
    # compression, de-esser. Applied before loudness measure/gain.
    voice_chain = ("highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,"
                   "equalizer=f=3500:t=q:w=1.2:g=2,equalizer=f=8000:t=q:w=1:g=-2,"
                   "deesser=i=0.4:m=0.5:f=0.5,"
                   "acompressor=threshold=-18dB:ratio=3:attack=5:release=120")
    target = (voice_chain + ",loudnorm=I=-14:TP=-1.5:LRA=11") if normalize else voice_chain
    # Pass 1: measure.
    measured = None
    try:
        if not normalize:
            raise RuntimeError('normalization disabled')
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(mp4), "-vn", "-af",
             target + ":print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, timeout=300,
        )
        match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, re.S)
        if match:
            measured = json.loads(match.group(0))
            print(f"Loudness before: {measured['input_i']} LUFS (target -14)")
    except Exception as exc:
        print(f"Loudnorm measure skipped/failed ({exc}); using single-pass." if normalize else "Mixing music without loudness normalization.")
    if measured and normalize:
        # Two-pass: loudnorm measures, we apply the exact gain it calls for.
        # (loudnorm's own linear mode caps gain at the true-peak ceiling and
        # landed at -15.6 LUFS on the test render; measured gain + gentle
        # soft-clip limiting lands at ~-14.3 LUFS, TP ~-1.1.)
        # v3 voice chain adds ~0.7 LU, so compensation is smaller than v2.
        gain = max(0.0, min(20.0, -14.0 - float(measured["input_i"]) + 0.85))
        af = voice_chain + f",volume={gain:.2f}dB,asoftclip=type=tanh:threshold=0.8"
        print(f"Applying measured gain +{gain:.1f} dB with soft-clip limiting")
    else:
        af = target
    tmp = mp4.with_suffix(".loud.mp4")
    if music and music.exists():
        # Voice normalized, bed already quiet; limiter guards true peak.
        filt = (f"[0:a]{af}[v];[1:a]volume=1.0[m];"
                f"[v][m]amix=inputs=2:duration=first:normalize=0,"
                f"alimiter=limit=0.84:level=false[a]")
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
               "-i", str(mp4), "-i", str(music),
               "-filter_complex", filt, "-map", "0:v", "-map", "[a]",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
               "-movflags", "+faststart", str(tmp)]
    else:
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
               "-i", str(mp4), "-af", af,
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
               "-movflags", "+faststart", str(tmp)]
    try:
        print("+", " ".join(cmd))
        subprocess.run(cmd, check=True, timeout=600)
        tmp.replace(mp4)
        print("Loudness normalized to -14 LUFS" + (" with music bed mixed under voice." if music else "."))
    except Exception as exc:
        print(f"WARNING: loudnorm/mix failed ({exc}); keeping original render.")
        tmp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, help="YAML script, e.g. scripts/example-economics-inflation.yaml")
    parser.add_argument("--engine", choices=["silent", "kokoro", "chatterbox"], default="silent")
    parser.add_argument("--voice", default="am_michael", help="Kokoro voice (default male am_michael)")
    parser.add_argument("--reference", help="Reference WAV for Chatterbox")
    parser.add_argument("--scale", type=float, default=1.0, help="Render scale, e.g. 0.5 for a fast preview")
    parser.add_argument("--out-dir", default="out")
    parser.add_argument("--no-music", action="store_true", help="Skip procedural music bed / whooshes")
    parser.add_argument("--no-loudnorm", action="store_true", help="Skip -14 LUFS normalization")
    args = parser.parse_args()

    if shutil.which("npx") is None:
        print("Node.js/npx not found. Install Node 20+ then run: npm install", file=sys.stderr)
        return 2
    if not (ROOT / "node_modules").exists():
        print("node_modules missing. Run: npm install", file=sys.stderr)
        return 2

    script = Path(args.script)
    if not script.is_absolute():
        script = ROOT / script

    # First pass with a temporary folder name; prepare validates the script.
    temp_build = ROOT / "build" / "_current"
    run([sys.executable, "tools/prepare_video.py", "--script", str(script), "--out-dir", str(temp_build)])
    props = json.loads((temp_build / "props.json").read_text(encoding="utf-8"))
    slug = slugify(props["title"])
    build_dir = ROOT / "build" / slug
    if build_dir.exists():
        shutil.rmtree(build_dir)
    shutil.move(str(temp_build), str(build_dir))

    generated = ROOT / "public" / "generated"
    generated.mkdir(parents=True, exist_ok=True)
    voice_name = f"{slug}-voice.wav"
    voice_cmd = [sys.executable, "tools/make_voice.py", "--script", str(script), "--engine", args.engine,
                 "--voice", args.voice, "--out", str(generated / voice_name)]
    if args.reference:
        voice_cmd += ["--reference", args.reference]
    run(voice_cmd)

    # v2: sync scene lengths to the actual voice so video never outlives it.
    timings_path = generated / (voice_name + ".timings.json")
    voice_seconds = sync_durations_to_voice(props, timings_path)
    total_seconds = sum(s["durationInFrames"] for s in props["scenes"]) / FPS

    props["audioFile"] = f"generated/{voice_name}"
    props_path = build_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = out_dir / f"{slug}.mp4"
    thumb = out_dir / f"{slug}-thumbnail.jpg"

    run(["npx", "remotion", "render", "src/index.ts", "FinanceShort", str(mp4),
         f"--props={props_path}", f"--scale={args.scale}"])
    run(["npx", "remotion", "still", "src/index.ts", "FinanceShort", str(thumb),
         f"--props={props_path}", "--frame=45", f"--scale={args.scale}"])

    # v2: music bed + loudness normalization (guarded; never breaks render).
    music_path = None
    if not args.no_music:
        try:
            starts, acc = [], 0.0
            for scene in props["scenes"]:
                starts.append(acc)
                acc += scene["durationInFrames"] / FPS
            music_path = build_dir / "music-bed.wav"
            make_music_bed(music_path, total_seconds, starts)
        except Exception as exc:
            print(f"WARNING: music bed generation failed ({exc}); continuing without music.")
            music_path = None
    if not args.no_loudnorm or music_path:
        loudnorm_and_mix(mp4, music_path, normalize=not args.no_loudnorm)

    shutil.copy(build_dir / "caption.txt", out_dir / f"{slug}-caption.txt")
    shutil.copy(build_dir / "sources.txt", out_dir / f"{slug}-sources.txt")
    print(f"\nDone:\n  Video:     {mp4}\n  Thumbnail: {thumb}\n  Caption:   {out_dir / (slug + '-caption.txt')}")
    if voice_seconds:
        print(f"  Voice:     {voice_seconds:.2f}s | Video: {total_seconds:.2f}s | tail {total_seconds - voice_seconds:+.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
