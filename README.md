# sigil-slop — Cybersigil

Turn a word into a mirrored symbol. Save it as editable stroke data, preview it in black and white, or render it as liquid chrome in Blender.

## Render library

Each word below produced a different stroke network with the same settings — seed **1**, mirrored, 9∶16. Select a render for a larger view or open its stroke data to reuse the design in Blender.

| CHROMEVOID | HYPERSTITION | NUMOGRAM |
|:---:|:---:|:---:|
| [![Twin chrome loops with long tapered points](docs/gallery/CHROMEVOID.jpg)](docs/gallery/CHROMEVOID.jpg) | [![A dense lattice of interlocking silver hooks](docs/gallery/HYPERSTITION.jpg)](docs/gallery/HYPERSTITION.jpg) | [![A winged chrome form with sweeping lower loops](docs/gallery/NUMOGRAM.jpg)](docs/gallery/NUMOGRAM.jpg) |
| [42 strokes · JSON](numogram/CHROMEVOID.json) | [46 strokes · JSON](numogram/HYPERSTITION.json) | [54 strokes · JSON](numogram/NUMOGRAM.json) |

[Make your own sigil](#quick-start) · [Render an archived design](#render-an-archived-design)

### Wallpaper studies

These six pieces explore other styles from the wider Cybersigil studio. Their separate generators live outside this repository.

| Silver blades | Liquid web |
|:---:|:---:|
| ![Symmetrical silver blades and rings on black](docs/gallery/sigil_middle_b.jpg) | ![Perforated wings spreading across a black field](docs/gallery/web_flow.jpg) |
| **Tribal chrome** | **Ink scribble** |
| ![A vertical cluster of polished thorns](docs/gallery/tribal_middle.jpg) | ![Black strands crossing a pale field](docs/gallery/scribble_middle.jpg) |
| **Flame** | **Liquid metal** |
| ![Reflective filaments with colored edges](docs/gallery/flame_middle_b.jpg) | ![Rounded pools of silver floating on black](docs/gallery/blob_middle.jpg) |

<a id="quick-start"></a>

## Quick start • Word and intent in Blender

Install Python 3.10+ and Blender with the `blender` command on PATH. From the project folder run:

```sh
python3 studio.py --open
```

Enter a **word** such as VOID, an optional **intent** such as “protect my focus”, and press Enter for automatic styling. Blender builds the scene in the background, saves it, renders a PNG and opens the editable scene. Omit `--open` to leave the results on disk. Each run creates a new folder under `sigil-output/` containing the PNG, .blend, stroke JSON and recipe.

For a quick test without prompts:

```sh
python3 studio.py VOID --intent "protect my focus" --size 128 --samples 1
```

The word defines the zone path. The normalized intent changes the seed reproducibly. Auto style uses English keywords in priority order. “Protect” selects thicker **shield** strokes, “calm” selects lighter **flow**, and “focus” selects slightly thinner **focus**. Unmatched phrases use **balanced**. This is a simple artistic mapping. Override it with `--style flow`, vary the design with `--seed 7`, or use `--no-mirror`. The recipe stores the word and effective seed, omitting the intent text. For private intents use the prompt so they stay out of shell history.

For a flat preview use `python3 studio.py --preview-only` with NumPy and FFmpeg installed. For the original lower-level workflow see below.

## Make your first sigil without Blender

Run these commands from the folder containing `sigil_engine.py`. Python 3 alone can create the stroke data.

```sh
python3 sigil_engine.py VOID 1 42 void.json --mirror
```

For a **PNG preview**, install NumPy in your Python environment and put FFmpeg on your PATH. Blender is optional.

```sh
python3 -m pip install numpy
ffmpeg -version
python3 sigil_engine.py VOID 1 42 void.json --mirror --png void.png 512 512
```

Open **void.png**. The terminal should report AQ 86, zones 4 → 6 → 9 → 4 and 26 strokes. Change the word to change the path. Change the seed to explore variations. Use fresh filenames to keep previous results.

| Argument | What it changes |
|---|---|
| `VOID` | Use ASCII letters and digits with at least one letter or digit. Quote phrases. Case and spaces affect the layout. |
| `1` | Aspect ratio as a decimal, width divided by height. Use `0.5625` for a 9×16 portrait. |
| `42` | Integer seed. Keep the exact input, seed, aspect and mirror setting to repeat a design with this engine version. |
| `void.json` | Output path for the strokes. The parent directory must exist. |
| `--mirror` | Folds the layout onto one side and reflects it. Omit for an asymmetric design. |
| `--png void.png 512 512` | Optional preview path, width and height. Match the aspect ratio above. |

## Render chrome

The following command uses a Unix-like shell and Blender on PATH. The renderer was tested with Blender 5.3.1 on Linux and selects NVIDIA OptiX. Other graphics backends are unverified. No existing Blender scene is needed.

```sh
env NETWORK=void.json blender -b --factory-startup --python-exit-code 1 -P cyberlattice.py -- 512 512 42 void-chrome.png 8
```

The final arguments are width, height, renderer seed, output path and sample count. **NETWORK selects your word geometry.** Omitting it loads a built-in composition. Begin at low resolution before increasing samples or size.

### Render an archived design

Use one of the stroke files from the library directly. This creates a small portrait proof with the original geometry. Lighting, thickness and sampling may differ from the gallery images.

```sh
env NETWORK=numogram/CHROMEVOID.json blender -b --factory-startup --python-exit-code 1 -P cyberlattice.py -- 360 640 1 chromevoid.png 8
```

### From strokes to chrome

| Input | Python preview | Blender render |
|:---:|:---:|:---:|
| **VOID** · seed 42 | ![Mirrored black strokes on white](docs/examples/void-preview.png) | ![The same shape in silver on black](docs/examples/void-chrome.png) |

Both images use the same stroke data. The Blender example uses one sample for a quick test.

## How the shape is built

1. The engine scores digits as 0–9 and letters as A=10 through Z=35. It reduces each value to a single digit by repeated digit sums. For VOID, the values 31, 24, 18 and 13 become 4, 6, 9 and 4.
2. It traces those zones on a jittered keypad. Repeated zones add loops. Complementary pairs, differences and triangular numbers guide the extra arcs and tendrils.
3. The renderer turns the paths into curves and gives them a reflective surface. The JSON preserves the paths so you can try other renderers.

The visual rules draw on [Agrippa’s planetary tables](https://www.esotericarchives.com/agrippa/agripp2b.htm) and the [CCRU Numogram](https://social.xenofem.me/media/946d5a03-8552-471e-9b4d-d0fa755ced07/Ccru%20Collected%20Writings.pdf#page=252). The keypad, hooks and chrome treatment are artistic adaptations.

## Where to go next

- [studio.py](studio.py) launches the word and intent workflow.
- [Dinosaur design notes](docs/DINOSAURS.md) propose a way to generate related creature variants in Blender.
- [sigil_engine.py](sigil_engine.py) contains the word mapping, geometry and preview.
- [cyberlattice.py](cyberlattice.py) builds the Blender scene and renders the curves.
- [Contributor and LLM guide](docs/LLM_GUIDE.md) explains the data format, regression checks and proposed improvements.

The companion Sigil Gallery is a separate local desktop app. The commands above work independently. Image-reference import and an interactive word editor are proposed features.
