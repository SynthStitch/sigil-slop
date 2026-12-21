# Cybersigil handoff for contributors and coding assistants

## Paste this into a new session

> I’m working on Cybersigil, a Python word-to-sigil generator with an optional Blender chrome renderer. Read README.md and docs/LLM_GUIDE.md, then inspect sigil_engine.py and the NETWORK branch of cyberlattice.py. My task is **[insert task here]**. Check which files are actually available. Preserve existing designs unless I request a change. Use a temporary directory for outputs, run the relevant checks below, and report what changed, what passed and what remains untested. If you only have the documentation, distinguish recommendations from verified code changes.

For a chat without filesystem access, attach the source snapshot alongside your request. For a quick design discussion, this guide and the README are enough.

## Current architecture

- `sigil_engine.build(word, aspect, seed, mirror)` returns `(strokes, zones, total)`. Import it for tests. The CLI writes only the strokes. Python's standard library handles geometry. NumPy and FFmpeg are loaded for the optional preview.
- A stroke has `pts` (ordered coordinate pairs), `taper` (exponent) and `sc` (radius multiplier). The frame is centered at zero with x from −aspect to +aspect and y from −1 to +1. Some extensions deliberately leave the frame. Mirrored strokes follow the original half.
- The raw input affects random placement even when scoring ignores punctuation. The generator uses a local random stream. Changing the order of draws can change every later stroke. Preserve the current behavior as V1 when introducing improved rules.
- Blender runs cyberlattice.py as a script. It clears the scene, reads NETWORK, resamples paths and creates geometry. Use a separate background Blender process. NSC changes network thickness. SAVE_BLEND and ANIM select alternate outputs. Clear inherited settings when testing stills.
- In the full studio, numogram/ contains archived designs. The companion gallery scans image folders. It has no generation API. Its local server and desktop launcher are separate from this portable source snapshot.

## Regression check

Run this with Python 3 from the project root. It also compares complete stroke arrays when the archived JSON files are present.

```python
import json
from pathlib import Path
from sigil_engine import build

strokes, zones, total = build("VOID", 1, 42, True)
assert (zones, total, len(strokes)) == ([4, 6, 9, 4], 86, 26)
assert build("VOID", 1, 42, True)[0] == strokes
for a, b in zip(strokes[:13], strokes[13:]):
    assert b["pts"] == [[-x, y] for x, y in a["pts"]]
for word, score, count in [("CHROMEVOID", 202, 42), ("HYPERSTITION", 286, 46), ("NUMOGRAM", 174, 54)]:
    paths, _, aq = build(word, 9/16, 1, True)
    assert (aq, len(paths)) == (score, count)
    archive = Path("numogram") / (word + ".json")
    if archive.exists():
        assert paths == json.loads(archive.read_text())
        print(word, "exact geometry match")
    else:
        print(word, "score and count only")
```

The archived settings were recovered by matching parsed geometry. Pixel-identical rendering has not been established. For renderer edits, compare the VOID preview and a small chrome render visually. Check the silhouette, open spaces and taper at the tips.

## Known issues and suggested priorities

1. Empty or punctuation-only input causes division by zero. Some Unicode characters fail or produce unintended scores. Validate before writing, explain the accepted alphabet and preserve existing valid recipes. Test blank text, ß, ², 0, repeated zones and invalid dimensions.
2. Save a versioned recipe beside the stroke list. Include exact input, seed, aspect, mirror, engine version and render settings. Keep the JSON list readable by existing renderers. Avoid exposing private words in shared exports.
3. The pair loop only draws a wall if the lower member is visited. For example, 5 alone misses the 4–5 cell. A revised mode could deduplicate sorted pairs. Test 4, 5, 45 and 54. Keep old fixtures unchanged.
4. For a gallery editor, start with word, seed, mirror, aspect, preview and explicit save. Add a single-job render queue later. Separate changing wallpaper from saving art. Recipe reuse and image-based style extraction are different features.
5. For standalone symbols, offer fit-with-margin alongside wallpaper bleed. Preserve a readable skeleton of blades, hooks and thorns, open negative space and liquid silver. Avoid dense foam and fine wiggling hair. For motion, favor broad, slow outward swells.

## Scope and operating notes

The project began as a local wallpaper studio. A Git remote, public release and redistribution license have not been established. Check before publishing assets. On the original workstation, read CLAUDE.md for hardware and long-job notes. Avoid replacing active wallpaper files. A previous 4K job exhausted video memory. Start with one low-resolution still. The standalone generator needs no running gallery or desktop configuration.

## Studio launcher and Blender MCP

Start with `studio.py` for interactive word and intent work. It calls the unchanged V1 engine. Intent is case-folded and whitespace-normalized. Four bytes of SHA-256 shift the seed. Keyword presets adjust NSC. This is deterministic art direction. To reconstruct a studio recipe use the saved word, effective_seed as --seed, an empty intent, the explicit style and the saved mirror, size and sample settings. Use --no-mirror for false. The launcher uses square framing.

The user reports that Blender MCP was used during original creation. The current launcher uses Blender's command line directly. MCP is optional. If connected, open the generated sigil.blend in a clean Blender session, inspect the camera and materials and save edits as a new file. Avoid running cyberlattice.py inside an active working scene because it resets Blender. When MCP is unavailable the background CLI still builds real Blender scenes.

Local workstation shortcut `~/.local/bin/cybersigil --open` writes each run under `~/Pictures/wallpapr/cybersigil/numogram/` for gallery discovery. The gallery is a separate app. The portable launcher defaults to sigil-output in the working directory. For a future creature builder read [Dinosaur variants](DINOSAURS.md).
