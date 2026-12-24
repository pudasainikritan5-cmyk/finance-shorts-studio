#!/usr/bin/env python3
"""Validate a YAML Short script and convert it to Remotion props.

Outputs props.json, voice_plan.json, caption.txt and sources.txt.
Only the standard library plus PyYAML are required.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("Missing PyYAML. Run: pip install -r requirements.txt", file=sys.stderr)
    raise

CATEGORIES = {"business", "personal-finance", "investing", "economics", "psychology", "history"}
SCENE_TYPES = {"hook", "bigNumber", "barChart", "lineChart", "comparison", "timeline", "moneyFlow", "list", "calculator", "quote", "question"}
NUMERIC_TYPES = {"bigNumber", "barChart", "lineChart", "comparison", "moneyFlow", "calculator", "timeline"}
PACE_WPM = {"slow": 125, "normal": 150, "fast": 175}
FPS = 30
NUMBER_RE = re.compile(r"(\$|%|\b\d+(?:[.,]\d+)?\b)")


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:70] or "finance-short"


def estimate_seconds(scene: dict) -> float:
    words = len(str(scene.get("narration", "")).split())
    wpm = PACE_WPM.get(str(scene.get("pace", "normal")), 150)
    intensity = float(scene.get("intensity", 0.5))
    # Very expressive delivery usually needs a little more air around phrases.
    seconds = (words / wpm) * 60 * (1 + max(0.0, intensity - 0.55) * 0.12)
    seconds += float(scene.get("pause_after", 0.25))
    return max(2.2, seconds)


def source_label(scene: dict) -> str:
    if scene.get("source_label"):
        return str(scene["source_label"])
    if scene.get("hypothetical"):
        return "Hypothetical example — not a prediction"
    source = scene.get("source") or {}
    if isinstance(source, dict) and source.get("name"):
        date = source.get("date") or source.get("accessed") or ""
        return f"Source: {source['name']}" + (f" ({date})" if date else "")
    return "Education, not financial advice"


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    if not data.get("title"):
        errors.append("Missing title")
    if data.get("category") not in CATEGORIES:
        errors.append(f"category must be one of {sorted(CATEGORIES)}")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return errors + ["scenes must be a non-empty list"]

    total_words = 0
    for i, scene in enumerate(scenes, 1):
        where = f"scene {i} ({scene.get('id', 'no id')})"
        if scene.get("type") not in SCENE_TYPES:
            errors.append(f"{where}: unknown type {scene.get('type')!r}")
        narration = str(scene.get("narration", "")).strip()
        if not narration:
            errors.append(f"{where}: narration is empty")
        total_words += len(narration.split())
        intensity = scene.get("intensity", 0.5)
        if not isinstance(intensity, (int, float)) or not 0 <= float(intensity) <= 1:
            errors.append(f"{where}: intensity must be between 0 and 1")
        if scene.get("pace", "normal") not in PACE_WPM:
            errors.append(f"{where}: pace must be slow, normal or fast")

        has_source = bool(scene.get("source") or scene.get("source_label"))
        hypothetical = bool(scene.get("hypothetical"))
        if scene.get("type") in NUMERIC_TYPES and not (has_source or hypothetical):
            errors.append(f"{where}: numeric scene needs source/source_label or hypothetical: true")
        if NUMBER_RE.search(narration) and scene.get("type") not in {"question"} and not (has_source or hypothetical):
            errors.append(f"{where}: narration contains a number but has no source or hypothetical label")
        if scene.get("type") == "quote" and not scene.get("attribution"):
            errors.append(f"{where}: quote scenes need attribution")

    if not 95 <= total_words <= 190:
        errors.append(f"Script is {total_words} words; aim for about 120-165 words for a 45-60 second Short")
    return errors


def build(data: dict) -> tuple[dict, dict, str, str]:
    scenes = []
    voice_lines = []
    source_lines = []
    for i, raw in enumerate(data["scenes"], 1):
        scene = dict(raw)
        scene.setdefault("id", f"scene-{i}")
        scene.setdefault("emotion", "clear")
        scene.setdefault("intensity", 0.5)
        scene.setdefault("pace", "normal")
        seconds = estimate_seconds(scene)
        scene["durationInFrames"] = int(round(seconds * FPS))
        scene["sourceLabel"] = source_label(scene)
        # Remove authoring-only fields before handing props to Remotion.
        for key in ["pause_after", "hypothetical", "source", "source_label"]:
            scene.pop(key, None)
        scenes.append(scene)
        voice_lines.append({
            "id": scene["id"],
            "text": scene["narration"],
            "emotion": scene["emotion"],
            "intensity": float(scene["intensity"]),
            "pace": scene["pace"],
            "pause_after": float(raw.get("pause_after", 0.25)),
            "estimated_seconds": round(seconds, 3),
        })
        source = raw.get("source")
        if raw.get("hypothetical"):
            source_lines.append(f"- {scene['id']}: Hypothetical worked example (labelled on screen).")
        elif isinstance(source, dict) and source.get("name"):
            bits = [str(source["name"])]
            if source.get("date") or source.get("accessed"):
                bits.append(str(source.get("date") or source.get("accessed")))
            if source.get("url"):
                bits.append(str(source["url"]))
            source_lines.append(f"- {scene['id']}: " + " | ".join(bits))
        elif raw.get("source_label"):
            source_lines.append(f"- {scene['id']}: {raw['source_label']}")

    props = {
        "title": data["title"],
        "category": data["category"],
        "channelName": data.get("channel_name", ""),
        "scenes": scenes,
    }
    if data.get("music_file"):
        props["musicFile"] = data["music_file"]
        props["musicVolume"] = float(data.get("music_volume", 0.08))

    hashtags = data.get("hashtags") or ["#finance", "#money", "#business", "#shorts"]
    if isinstance(hashtags, str):
        hashtags = hashtags.split()
    caption = "\n\n".join([
        str(data["title"]),
        str(data.get("caption") or data.get("hook") or "How money and business really work."),
        "Education only — not financial advice. Numbers are sourced or labelled as hypothetical examples.",
        " ".join(hashtags),
    ]) + "\n"
    sources = "Sources and number labels\n" + ("\n".join(source_lines) if source_lines else "- No numeric claims.") + "\n"
    voice_plan = {"title": data["title"], "category": data["category"], "lines": voice_lines}
    return props, voice_plan, caption, sources


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, help="YAML script file")
    parser.add_argument("--out-dir", help="Output folder (default: build/<slug>)")
    args = parser.parse_args()

    script_path = Path(args.script)
    data = yaml.safe_load(script_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        print("Script YAML must be a mapping/object at the top level.", file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print("Validation failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 2

    props, voice_plan, caption, sources = build(data)
    out_dir = Path(args.out_dir) if args.out_dir else Path("build") / slugify(str(data["title"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "props.json").write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "voice_plan.json").write_text(json.dumps(voice_plan, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "caption.txt").write_text(caption, encoding="utf-8")
    (out_dir / "sources.txt").write_text(sources, encoding="utf-8")

    total_frames = sum(scene["durationInFrames"] for scene in props["scenes"])
    words = sum(len(line["text"].split()) for line in voice_plan["lines"])
    print(f"OK: {data['title']}")
    print(f"Scenes: {len(props['scenes'])} | Words: {words} | Estimated duration: {total_frames / FPS:.1f}s")
    print(f"Wrote: {out_dir}/props.json, voice_plan.json, caption.txt, sources.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
