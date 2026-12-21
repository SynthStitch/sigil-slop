"""Interactive word and intent launcher for the Cybersigil Blender scene."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from sigil_engine import build

ROOT = Path(__file__).resolve().parent
STYLES = {
    "balanced": (1.0, ()),
    "shield": (1.22, ("protect", "protection", "guard", "shield", "strength")),
    "flow": (0.78, ("calm", "peace", "flow", "release", "serenity")),
    "focus": (0.92, ("focus", "clarity", "precision", "concentrate")),
}


def design(word, intent, seed, style, mirror):
    word = word.strip()
    if not re.fullmatch(r"[A-Za-z0-9 ]{1,48}", word):
        raise ValueError("Use 1–48 ASCII letters, numbers or spaces with at least one letter or digit.")
    phrase = " ".join(intent.casefold().split())
    if len(phrase) > 240:
        raise ValueError("Use up to 240 characters of intent.")
    if style == "auto":
        tokens = set(re.findall("[a-z]+", phrase))
        style = next((k for k, (_, keys) in STYLES.items() if tokens.intersection(keys)), "balanced")
    offset = int.from_bytes(hashlib.sha256(phrase.encode()).digest()[:4], "big") if phrase else 0
    effective = (seed + offset) % (2**31)
    paths, zones, total = build(word, 1, effective, mirror)
    recipe = dict(version=1, word=word, seed=seed, effective_seed=effective, style=style,
                  thickness=STYLES[style][0], mirror=mirror, aspect=1, zones=zones, aq=total)
    return paths, recipe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("word", nargs="?")
    parser.add_argument("--intent", default=None)
    parser.add_argument("--style", choices=["auto", *STYLES], default="auto")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-mirror", action="store_true")
    parser.add_argument("--size", type=int, choices=[128, 256, 512, 1024], default=512)
    parser.add_argument("--samples", type=int, choices=[1, 4, 8, 16, 32], default=8)
    parser.add_argument("--out", type=Path, default=Path.cwd() / "sigil-output")
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--open", action="store_true", help="Open the finished scene in Blender")
    args = parser.parse_args()
    word, intent, style = args.word, args.intent, args.style
    if word is None:
        word = input("Word or short phrase: ")
        if intent is None:
            intent = input("Intent (optional): ")
        if style == "auto":
            style = input("Style [auto / shield / flow / focus / balanced]: ").strip().lower() or "auto"
            if style not in ("auto", *STYLES):
                parser.error("Unknown style")
    try:
        paths, recipe = design(word, intent or "", args.seed, style, not args.no_mirror)
    except ValueError as exc:
        parser.error(str(exc))
    if not args.preview_only and not shutil.which("blender"):
        parser.error("Blender must be on PATH for rendering.")
    args.out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="sigil-", dir=args.out.resolve()))
    print(f"Output: {folder}\nStyle: {recipe['style']} | AQ: {recipe['aq']} | Zones: {recipe['zones']}", flush=True)
    network, scene, image = folder/"strokes.json", folder/"sigil.blend", folder/"sigil.png"
    network.write_text(json.dumps(paths))
    recipe.update(size=args.size, samples=args.samples)
    (folder/"recipe.json").write_text(json.dumps(recipe, indent=2))
    if args.preview_only:
        from sigil_engine import preview
        preview(paths, 1, str(folder/"preview.png"), args.size, args.size, thick=0.018*recipe["thickness"])
        return
    env = os.environ.copy()
    env.pop("ANIM", None)
    env.update(NETWORK=str(network), NSC=str(recipe["thickness"]), SAVE_BLEND=str(scene))
    marker = folder / ".rendered"
    env["SIGIL_DONE"] = str(marker)
    # Run the existing scene builder, then render that same scene in this process.
    command = ["blender", "-b", "-noaudio", "--factory-startup", "--python-exit-code", "1",
               "-P", str(ROOT/"cyberlattice.py"), "--python-expr",
               "import bpy, os, pathlib; result=bpy.ops.render.render(write_still=True); "
               "assert 'FINISHED' in result; pathlib.Path(os.environ['SIGIL_DONE']).touch()",
               "--", str(args.size), str(args.size), str(recipe["effective_seed"]), str(image), str(args.samples)]
    with subprocess.Popen(command, env=env) as job:
        try:
            while job.poll() is None and not marker.exists():
                try:
                    job.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    pass
            try:
                status = job.wait(timeout=8)
            except subprocess.TimeoutExpired:
                # Only this background child, after the synchronous render finished.
                print("Blender stalled during shutdown after rendering. Closing the background process.")
                job.kill()
                job.wait()
            else:
                if status:
                    raise SystemExit(f"Blender exited with status {status}")
        except KeyboardInterrupt:
            job.kill()
            raise
    if not marker.exists():
        raise SystemExit("Blender did not confirm render completion.")
    marker.unlink()
    if not all(p.is_file() and p.stat().st_size for p in [scene, image]):
        raise SystemExit("Incomplete Blender output. Check the render messages.")
    print(f"Saved {image} and {scene}")
    if args.open:
        subprocess.Popen(["blender", str(scene)])


if __name__ == "__main__":
    main()
