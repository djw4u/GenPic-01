# Manual: the control panel

`generate-SVG-01.ipynb` is a notebook with a control panel for making SVG
pictures. You need no programming.

## Start

There are three ways to the same panel:

| Way | What you need |
|---|---|
| [in the browser](https://mybinder.org/v2/gh/djw4u/GenPic-01/main?urlpath=voila%2Frender%2Fgenpic-app.ipynb) through mybinder.org | nothing |
| notebook on your computer | uv and this project |
| page without code on your computer | uv and this project |

**In the browser:** the start takes a minute or more. Saving gives a download
link. Pictures, settings and *my palettes* are gone when you close the page or
do nothing for about ten minutes, so download what you want to keep. A saved
SVG can be opened again later. The service is free and run by a community; now and
then it is slow or full. Then try again later.

**Notebook:** in the project folder:

```sh
uv run jupyter lab generate-SVG-01.ipynb
```

The first start takes a little longer, because [uv](https://docs.astral.sh/uv/)
fetches what is missing. Click into the first code cell and press
**Shift + Enter**. The panel appears below the cell.

**Page without code:** `uv run voila genpic-app.ipynb` opens it in your browser.
Stop it with Ctrl+C in the terminal.

## Your first picture

1. Choose an **Example** in the tab *Structure*.
2. Press **New picture** until you like one.
3. Press **Save SVG** or **Save PNG**. In the notebook the file is now in the
   folder `svg`. The link **Download** gives you a copy through the browser; on the
   page without code this is the only way.

Nothing is saved before you press a save button. **Undo** goes back up to 100
changes.

## Beside the picture

| Control | Meaning |
|---|---|
| **New picture** | everything is chosen again with a new seed |
| **Seed** | the number all random choices come from. The same settings with the same seed give the same picture. You can type one in |
| **Undo** | takes back the last change |
| **Keep** | what is ticked stays as it is, figure by figure, when you press **New picture** or choose a variant |
| **Save SVG / PNG** | writes `pic-<date>-<time>` into the folder set under *Save & open*; on the page without code: makes a download link |

*Example:* you like the colours, but not the shapes. Tick **Colours** and press
**New picture**: every figure keeps its colour, everything else changes.
**Positions** can only be kept with the structure *random*; with the others the
structure sets the positions.

## The tabs

### Structure
How the figures are arranged. The sliders depend on the structure:

| Structure | Arrangement |
|---|---|
| `random` | anywhere |
| `grid`, `honeycomb` | in cells, which also set the size of the figures |
| `spiral`, `circles`, `sunflower` | around the centre |
| `wave` | on wave lines |
| `lines` | lines from a few starting points; draws nothing but lines |

**draw in random order** changes which figure lies on top of another.

### Shapes
Tick one or more shapes. The sliders have two ends: every figure gets a value
between them. Put both ends together for one fixed value. Lines and arcs have
only an outline and no fill.

### Colours
- Choose first whether you change the **Fill** or the **Outline**.
- **Use** takes a palette. **with colours** filters by number of colours; 20
  means 20 or more.
- **New random colours** makes as many colours as you enter beside it.
- **Add to my palettes** stores the present colours in `my-palettes.json`.
  Choose *my palettes* to use them again.
- **another palette for every new picture** also changes the palette with
  **New picture** and in the variants.

### Variants
**Show nine variants** draws nine pictures with other seeds. **Take** goes on
with one of them. The nine stay there, so you can compare. What is ticked under
**Keep** is the same in all nine.

### Save & open
- **Author** is stored in the picture file. It starts with `J. Wendt`, the author
  of GenPic: enter your own name. This also changes the copyright line.
- **Copyright** is the small text at the bottom left. Leave it empty for none.
- **Open a picture** goes on with a saved SVG. This works with pictures made by
  the present GenPic (from November 2026), not with PNG files.
- **Show controls** shows all settings as JSON, for use in Python.

To start with your name, change the cell: `panel = studio(author='Your Name')`.

## When something goes wrong

| What you see | What to do |
|---|---|
| A red message below the picture | The present settings do not fit together. The message names the setting, the last good picture stays. Change it, or press **Undo**. |
| `Choose at least one shape.` | Tick a shape. |
| `… no GenPic controls found` | The file was not made by GenPic, or by an old version. |
| No panel, only text such as `Tab(children=…` | Reload the page and run the cell again. |
| The panel does not react | Choose **Kernel → Restart Kernel and Run All Cells**. |
| `ModuleNotFoundError: gp_notebook` | Start Jupyter in the project folder. |

## The other notebooks

| Notebook | Content |
|---|---|
| `generate-SVG-02-examples.ipynb` | making pictures in Python; an example for each newer shape and structure |
| `generate-SVG-03-palettes.ipynb` | looking at, making and saving palettes in Python |

"Run All" writes no files in any of them; to save, set `SAVE = True` in the cell.

## From the panel to Python

```python
from gp_basics import make_picture, save_picture

controls = panel.controls               # a copy of the settings
controls['seed'] = 42
save_picture(make_picture(controls))
```

Everything about controls is in [MANUAL.md](MANUAL.md).
