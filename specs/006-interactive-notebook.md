# Spec 006 — Interactive notebook for other people

Status: **proposed**. Only the English copy (`generate-SVG-01.py`) and its
manual (`MANUAL-generate-SVG-01.md`) exist. Everything under "Proposals" is
a suggestion and is not built yet.
Builds on: specs 001–005

## Purpose

The notebook `GPGH02-SVG-Generator.ipynb` was written for its author. This
spec proposes how a person who has never seen GenPic can make, vary and save
a picture without writing Python or JSON.

**Goal:** from opening the notebook to the first own, saved picture without
editing code.

**Not in scope:** new shapes or structures, a change of the controls format,
replacing the Python functions. Everything the panel does must also be
possible in code, and existing controls must keep giving the same pictures.

## Starting point: `generate-SVG-01.py`

- An English copy of `GPGH02-SVG-Generator.ipynb`: the same 42 cells in the
  same order with the same code. Only texts, comments and one printed line
  are translated. The original stays as it is.
- It is a notebook stored as text in the *py:percent* format: each cell starts
  with `# %%`. It holds no outputs, so changes are easy to review in git.
- JupyterLab shows it as a notebook when `jupytext` is available; the manual
  says how. No dependency was added to the project.

## What stands in the way today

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

## Proposals

### Step 1 — Remove the hurdles (small, useful on its own)

1. **Author from the controls.** New optional key `canvas.author`. If it is
   missing, the text stays `Picture by J. Wendt`, so old pictures stay
   identical. The notebook asks for a name once and uses it for author and
   copyright.
2. **Lower `requires-python` to `>=3.10`.**
3. **README.md** in English: one picture, three commands, link to the manual.
4. **Save only on request.** The save cell does nothing unless asked to, so
   "Run all" writes no files.
5. **Own palettes in an own file**, `my-palettes.json`, ignored by git. The
   functions already accept a `palette_file`.

### Step 2 — Control panel

6. **New module `gp_notebook.py`** with `show`, `example` and the panel. The
   notebook then starts with two lines: `from gp_notebook import *` and
   `studio()`.
7. **The panel**, with the picture beside it, redrawn at every change:

   ```
   Start from   [ honeycomb  v ]        +----------------------+
   Structure    [ honeycomb  v ]        |                      |
     rows       ----o------- 11         |                      |
     columns    ---o-------- 9          |       picture        |
   Shapes       [x] ngon [x] star ...   |                      |
   Colours      [ palette 533 v ] ####  |                      |
   Background   [ #1E1E2A ]             +----------------------+
   Seed         [ 5 ] [New picture]     [Save] [Undo] [Show controls]
   ```

   - The sliders follow the structure: only keys it knows are shown
     (`STRUCTURE_KEYS`).
   - **New picture** changes only the seed. The seed stays visible, so a good
     picture can be found again.
   - **Save** writes the SVG and shows the file name as a download link.
   - **Undo** goes back one change.
   - **Show controls** gives the JSON, as a bridge to working in code.
8. **Errors in plain words** below the panel instead of a traceback. The
   messages of `validate_controls` already name the key; the last good picture
   stays visible.

### Step 3 — Choosing and sharing

9. **Contact sheet:** nine variants with nine seeds; click one to go on with
   it. This suits GenPic best, as choosing is easier than setting values.
10. **Lock attributes:** keep colours, vary shapes, or the other way round.
11. **Palette browser** with colour stripes, filtered by number of colours.
12. **Open a saved picture** by file upload and go on from its controls.
13. **PNG export** for people who cannot use SVG. Needs a new dependency.
14. **Three short notebooks** instead of one: *Start*, *Examples*, *Palettes*.
    The roadmap moves out of the notebook.

### Step 4 — Without installation (only if the repository becomes public)

15. **Start link** for Binder, so that the notebook runs in the browser.
16. **Voilà page** (approach B) that hides the code.

Order: step 1, then 2, then 9 and 10. The rest as needed.

## Acceptance (for steps 1 and 2)

1. Without `canvas.author`, the reference pictures are identical to before.
2. With `canvas.author`, the picture contains that name and not `J. Wendt`.
3. All tests pass with the oldest and the newest supported Python.
4. "Run all" creates and changes no files.
5. For each example file, the panel shows the same picture as
   `make_picture(load_controls(file))`.
6. The controls shown by the panel make the same picture in code.
7. An invalid value gives a message and no traceback; the last picture stays.
8. Someone who does not know GenPic saves an own picture without editing code.

`gp_notebook.py` separates building controls (tested with pytest) from the
widgets (thin, tested by setting their values).

## Open decisions

1. Should the repository become public? Steps 1 and 2 also help without this;
   step 4 depends on it.
2. Which name should pictures by other people carry when they enter none:
   none at all, or `GenPic`? (Proposal: none.)
3. Should `generate-SVG-01.py` replace the German notebook later, or should
   both be kept? Two copies have to be maintained twice. (Proposal: develop
   only the English one further.)
