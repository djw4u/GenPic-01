# Spec 006 — Interactive notebook for other people

Status: implemented
Builds on: specs 001–005

## Purpose

The notebook `GPGH02-SVG-Generator.ipynb` was written for its author. This
spec proposes how a person who has never seen GenPic can make, vary and save
a picture without writing Python or JSON.

**Goal:** from opening the notebook to the first own, saved picture without
editing code.

**Not in scope:** new shapes or structures, a change of the controls format
except for the optional `canvas.author`, replacing the Python functions. Everything the panel does must also be
possible in code, and existing controls must keep giving the same pictures.

## Notebooks

The German `GPGH02-SVG-Generator.ipynb` stays as it is. For everyone else there
are three English notebooks: `generate-SVG-01.ipynb` (control panel),
`generate-SVG-02-examples.ipynb` (code) and `generate-SVG-03-palettes.ipynb`.
They are stored without outputs. A first version kept them as `.py` text files;
Jupyter did not open those reliably as notebooks, so they are `.ipynb` now.

## What stood in the way

| # | Observation | Effect on others |
|---|---|---|
| 1 | Values are changed in nested dictionaries, e.g. `controls['attributes']['fill'] = {'func': ..., 'input': [[...]]}` | needs Python and the controls format |
| 2 | No sliders, menus or buttons; every try means editing and running several cells | slow to explore |
| 3 | "Run all" saves a new picture every time | `svg/` fills up with unwanted files |
| 4 | Every picture contains `Picture by J. Wendt` (fixed in `picture_to_svg`), and all eight example files set the copyright `© d-j-w, Hamburg …` | other people's pictures carry the wrong author |
| 5 | `requires-python` is `>=3.15` | shuts out most installed Pythons, without need: all 273 tests also pass with 3.10, 3.12 and 3.14 |
| 6 | No README; the repository is private | nobody can find or start it |
| 7 | `add_palette` writes to `color-palettes.json`, a file of the project | own palettes get mixed with the supplied ones |
| 8 | Helpers `show` and `example` live in cells; workflow, roadmap, examples and palettes share one notebook | long, and an error appears when cells are run out of order |

In favour: a picture is made in about 1–23 ms (measured with the eight
example files), so it can follow a slider live, and `ipywidgets` is already
installed as a part of `jupyter`.

## Approaches

| | Approach | For | Against |
|---|---|---|---|
| **A** | **Control panel with `ipywidgets` in Jupyter** (recommended) | already installed; code and panel side by side; `gp_basics` is reused | the user still needs Jupyter |
| B | A, shown as a web page without code with Voilà | looks like an app | one more dependency; needs a running server; makes sense only once A exists |
| C | Rewrite as a marimo notebook | reactive; is a `.py` file by nature | new tool to learn, all cells rewritten, new dependency |
| D | Web page with JavaScript | nothing to install | the drawing code would exist twice and could drift apart |

Recommended: **A**, and B later if people without Jupyter should use it.
C and D are not worth their cost at present.

## Built

### Step 1 — Hurdles removed

- **Author:** optional key `canvas.author`, a non-empty text. Missing: `J. Wendt`,
  so old pictures stay identical. In the panel the field starts with this name;
  another name also replaces the copyright by `© <name> <year>`.
- **`requires-python` is `>=3.10`.**
- **`README.md`** with a picture and three commands.
- **"Run All" writes no files.** Saving needs a button or `SAVE = True`.
- **Own palettes** go to `my-palettes.json`, ignored by git. `add_palette` starts
  such a file when it does not exist, but never the supplied one.

### Step 2 — Control panel

`gp_notebook.py`: `studio()` returns a `Studio`, shown as the panel.

- Its state is a pair: the *controls* and the *kept* entries that replace some of
  them. `Studio.controls` puts both together. Widgets change the state only when
  a person uses them, so an example file gives exactly its own picture.
- The first part of the module changes controls without knowing widgets
  (`with_structure`, `with_shapes`, `with_range`, `with_colours`, `with_seed`, …).
  Each function returns a changed copy; what a structure or shape needs, such as
  a size or an outline, is added.
- Sliders follow the structure and the shapes. A slider for an attribute has two
  ends; the entry becomes `random_choice` of the steps between them.
- An invalid state gives a message; the last good picture stays, saving is off.
- Undo keeps 100 steps; dragging a slider is one step.

### Step 3 — Choosing and sharing

- **Nine variants** with nine seeds.
- **Keep:** `fixed_values` turns the present values of an attribute into a
  `fifo_loop` list, so every figure keeps its value under another seed. This
  needs no change of the format. Positions can be kept with `random` only.
- **Palettes that change with the seed:** a new seed resolves references to
  `"random"` and `{"generate": n}` again, unless the colours are kept.
- **Palette browser**, filter by number of colours, own palettes. Own palettes are
  written into the controls as plain colours, as their file is not part of GenPic.
- **Open a saved picture** (`controls_from_svg`).
- **PNG** with the package `resvg-py`.
- **Three notebooks**; the roadmap is now in `ROADMAP.md`.

### Step 4 — Without installation

- **`genpic-app.ipynb`** holds a short text and `studio(web=True)`. Voilà shows it as
  a page without code, locally or on a server.
- **`web=True`:** saving makes a download link and writes no file; the field for the
  folder is hidden. Own palettes last until the page is closed.
- **mybinder.org** builds the public repository from `binder/` (Python version and
  the same package versions as `uv.lock`). The README links to the page and to the
  notebooks. Nothing is stored there, and there is no guarantee that the service
  is available.

## Acceptance

1. Without `canvas.author`, the reference pictures are identical to before.
2. With `canvas.author`, the picture contains that name and not `J. Wendt`.
3. All tests pass with the oldest and the newest supported Python.
4. "Run All" creates and changes no files.
5. For each example file, the panel shows the same picture as
   `make_picture(load_controls(file))`.
6. The controls shown by the panel make the same picture in code.
7. An invalid value gives a message and no traceback; the last picture stays.
8. **Keep** leaves the kept values of every figure unchanged under a new seed.
9. A saved picture that is opened again is identical, except for the timestamp.
10. Someone who does not know GenPic saves an own picture without editing code
    (to be tried with a person).
11. The page shows no code, and saving writes no picture on the server.

Tests: `tests/test_sharing.py`, `tests/test_notebook.py`.
