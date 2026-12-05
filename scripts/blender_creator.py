#!/usr/bin/env python3
"""Create Blender scenes from a safe JSON spec or a local Ollama prompt.

No generated Python is executed. The only code run inside Blender is the
repository-owned blender_worker.py, which consumes a validated JSON document.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKER = ROOT / "scripts" / "blender_worker.py"
ALLOWED_TYPES = {"cube", "sphere", "cylinder", "cone", "torus", "monkey"}
ALLOWED_MOTION = {"none", "spin", "float"}


def _vector(value, label, low, high):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{label} must be an array of exactly 3 numbers")
    result = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
            raise ValueError(f"{label} must contain finite numbers")
        if not low <= float(item) <= high:
            raise ValueError(f"{label} values must be between {low} and {high}")
        result.append(float(item))
    return result


def validate_spec(spec):
    """Validate a small declarative scene format; never accept executable code."""
    if not isinstance(spec, dict):
        raise ValueError("Scene spec must be a JSON object")
    allowed_top = {"title", "duration_seconds", "fps", "resolution", "objects"}
    if set(spec) - allowed_top:
        raise ValueError("Unsupported scene fields: " + ", ".join(sorted(set(spec) - allowed_top)))
    title = spec.get("title", "AI Blender Scene")
    if not isinstance(title, str) or not title.strip() or len(title) > 80:
        raise ValueError("title must be 1-80 characters")
    duration = spec.get("duration_seconds", 5)
    fps = spec.get("fps", 24)
    if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= 20:
        raise ValueError("duration_seconds must be an integer from 1 to 20")
    if isinstance(fps, bool) or fps not in (24, 30):
        raise ValueError("fps must be 24 or 30")
    resolution = spec.get("resolution", [1280, 720])
    if resolution not in ([1280, 720], [1920, 1080]):
        raise ValueError("resolution must be [1280, 720] or [1920, 1080]")
    objects = spec.get("objects")
    if not isinstance(objects, list) or not 1 <= len(objects) <= 30:
        raise ValueError("objects must contain between 1 and 30 objects")
    cleaned = []
    for index, obj in enumerate(objects):
        if not isinstance(obj, dict):
            raise ValueError(f"objects[{index}] must be an object")
        allowed = {"name", "type", "location", "scale", "rotation", "color", "motion"}
        if set(obj) - allowed:
            raise ValueError(f"objects[{index}] contains unsupported fields")
        name = obj.get("name", f"Object_{index + 1}")
        kind = obj.get("type", "cube")
        if not isinstance(name, str) or not name.strip() or len(name) > 40:
            raise ValueError(f"objects[{index}].name must be 1-40 characters")
        if not isinstance(kind, str) or kind not in ALLOWED_TYPES:
            raise ValueError(f"objects[{index}].type must be one of {sorted(ALLOWED_TYPES)}")
        motion = obj.get("motion", "spin")
        if not isinstance(motion, str) or motion not in ALLOWED_MOTION:
            raise ValueError(f"objects[{index}].motion must be one of {sorted(ALLOWED_MOTION)}")
        cleaned.append({
            "name": name.strip(),
            "type": kind,
            "location": _vector(obj.get("location", [0, 0, 0]), f"objects[{index}].location", -20, 20),
            "scale": _vector(obj.get("scale", [1, 1, 1]), f"objects[{index}].scale", 0.05, 10),
            "rotation": _vector(obj.get("rotation", [0, 0, 0]), f"objects[{index}].rotation", -360, 360),
            "color": _vector(obj.get("color", [0.2, 0.5, 0.9]), f"objects[{index}].color", 0, 1),
            "motion": motion,
        })
    return {
        "title": title.strip(),
        "duration_seconds": duration,
        "fps": fps,
        "resolution": list(resolution),
        "objects": cleaned,
    }


def generate_spec(prompt, model, endpoint):
    system = (
        "You create simple Blender 3D scene specifications. Return ONLY valid JSON, no markdown. "
        "Use exactly these top-level keys: title, duration_seconds, fps, resolution, objects. "
        "Each object uses only name,type,location,scale,rotation,color,motion. "
        "Allowed types: cube,sphere,cylinder,cone,torus,monkey. Allowed motion: none,spin,float. "
        "Use 1-20 seconds, fps 24 or 30, resolution [1280,720]. Use 1-20 objects. "
        "Coordinates -20..20, scales 0.05..10, rotations -360..360 degrees, colors 0..1. "
        "Create a visually coherent scene with sensible object sizes and positions."
    )
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "options": {"temperature": 0.2},
    }
    request = urllib.request.Request(
        endpoint.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
        content = result.get("message", {}).get("content", "")
        return validate_spec(json.loads(content))
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(
            f"Could not create a valid scene with Ollama: {exc}. "
            f"Check that Ollama is running and model '{model}' is installed."
        ) from exc


def find_blender(explicit):
    candidate = explicit or os.environ.get("BLENDER_EXE") or shutil.which("blender")
    if not candidate:
        return None
    path = pathlib.Path(candidate).expanduser()
    if path.exists() and path.is_file():
        return str(path.resolve())
    return shutil.which(candidate)


def main():
    parser = argparse.ArgumentParser(description="Generate a 3D Blender scene and MP4 using local Ollama.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--prompt", help="Describe the 3D scene in natural language.")
    source.add_argument("--spec", help="Use a validated JSON scene specification.")
    parser.add_argument("--output-dir", default="blender-output", help="Directory for .blend, .mp4 and scene JSON.")
    parser.add_argument("--blender", help="Path to Blender executable; alternatively set BLENDER_EXE.")
    parser.add_argument("--check", action="store_true", help="Check whether Blender can be located.")
    args = parser.parse_args()

    blender = find_blender(args.blender)
    if args.check:
        if blender:
            print(f"Blender found: {blender}")
            return 0
        print("Blender was not found. Install Blender or set BLENDER_EXE.", file=sys.stderr)
        return 1
    if not args.prompt and not args.spec:
        parser.error("provide either --prompt or --spec")
    if not blender:
        print("Blender was not found. Install Blender or set BLENDER_EXE.", file=sys.stderr)
        return 1

    try:
        if args.prompt:
            model = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b").strip()
            endpoint = os.environ.get("OLLAMA_URL", "http://localhost:11434")
            scene_spec = generate_spec(args.prompt, model, endpoint)
        else:
            scene_spec = validate_spec(json.loads(pathlib.Path(args.spec).read_text(encoding="utf-8")))

        output_dir = pathlib.Path(args.output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        spec_path = output_dir / "scene-spec.json"
        spec_path.write_text(json.dumps(scene_spec, indent=2), encoding="utf-8")
        command = [
            blender, "--background", "--factory-startup", "--python", str(WORKER),
            "--", "--spec", str(spec_path), "--output-dir", str(output_dir),
        ]
        print("Starting Blender background render...")
        completed = subprocess.run(command, cwd=ROOT, check=False)
        if completed.returncode:
            print(f"Blender exited with code {completed.returncode}.", file=sys.stderr)
            return completed.returncode
        print(f"Finished. Output folder: {output_dir}")
        print(f"Scene: {output_dir / 'scene.blend'}")
        print(f"Video: {output_dir / 'animation.mp4'}")
        return 0
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"Blender Creator failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
