#!/usr/bin/env python3
"""Render one Short: prepare -> voice -> Remotion MP4 + thumbnail."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT, check=True)


def slugify(text: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70] or "finance-short"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, help="YAML script, e.g. scripts/example-economics-inflation.yaml")
    parser.add_argument("--engine", choices=["silent", "kokoro", "chatterbox"], default="silent")
    parser.add_argument("--voice", default="af_bella")
    parser.add_argument("--reference", help="Reference WAV for Chatterbox")
    parser.add_argument("--scale", type=float, default=1.0, help="Render scale, e.g. 0.5 for a fast preview")
    parser.add_argument("--out-dir", default="out")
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

    shutil.copy(build_dir / "caption.txt", out_dir / f"{slug}-caption.txt")
    shutil.copy(build_dir / "sources.txt", out_dir / f"{slug}-sources.txt")
    print(f"\nDone:\n  Video:     {mp4}\n  Thumbnail: {thumb}\n  Caption:   {out_dir / (slug + '-caption.txt')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
