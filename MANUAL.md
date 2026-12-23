# GenPic Manual

GenPic makes SVG pictures from a **controls file**: a JSON file that says
which shapes to draw, where to put them, and which colours to use. Random
choices come from a seed, so the same controls always give the same
picture, and every saved picture carries its controls so it can be made
again.

## Setup

GenPic needs Python 3.10 or newer and [uv](https://docs.astral.sh/uv/).

```sh
uv sync                  # creates .venv with lxml, jupyter and pytest
uv run pytest            # runs the tests
uv run jupyter lab       # opens the notebook GPGH02-SVG-Generator.ipynb
```

## Quick start

```python
from gp_basics import load_controls, make_picture, save_picture

controls = load_controls('controls_spiral.json')
svg = make_picture(controls)
fname = save_picture(svg)                  # svg/pic-<timestamp>.svg
fname = save_picture(svg, compressed=True) # svg/pic-<timestamp>.svgz
```

Make a saved picture again:

```python
from gp_basics import load_picture_controls, make_picture

controls = load_picture_controls('svg/pic-20261115-1742-52378148.svg')
svg = make_picture(controls)   # identical, except the copyright timestamp
```

The example files `controls_grid.json`, `controls_random.json`,
`controls_spiral.json`, `controls_circles.json`, `controls_lines.json`,
`controls_honeycomb.json`, `controls_wave.json` and `controls_sunflower.json`
show one structure each. Copy one and change it.

## The controls file

```json
{
  "format": 1,
  "seed": 20161230,
  "canvas":    { ... },
  "structure": { "type": "grid", "rows": 12, "columns": 6 },
  "attributes": {
    "shape": { "func": "random_choice", "input": [["rect", "circle", "polygon"]] },
    "fill":  { "func": "random_choice", "input": [{ "palette": 533 }] }
  }
}
```

| Key | Required | Meaning |
|---|---|---|
| `format` | yes | Always `1`. |
| `seed` | no | Integer; the sign makes no difference to the figures. Missing: `load_controls` chooses one and it is stored in the picture. Controls built in Python need one. |
| `canvas` | no | Size, background, copyright (below). |
| `structure` | no | How many figures and where (below). Default: 50 random figures. |
| `attributes` | yes | How each figure attribute is chosen. |

Loading checks the whole file. A mistake gives a `ValueError` that names the
key or attribute, for example `attribute 'widht': unknown attribute`.

### Attributes

Each attribute is `{"func": ..., "input": [...]}`. The input is always a
list holding one list:

| `func` | `input` | Gives |
|---|---|---|
| `random_choice` | `[[a, b, c]]` | one of the values |
| `random_randint` | `[[min, max]]` | an integer, both ends included |
| `random_randrange` | `[[start, stop, step]]` | like Python's `range`, stop excluded |
| `fifo_loop` | `[[a, b, c]]` | `a, b, c, a, b, …` in turn, figure by figure |

To fix a value, use `random_choice` with one value: `[["round"]]`.

Attribute names:

| Attribute | Used by | Meaning |
|---|---|---|
| `shape` (required) | all | `rect`, `circle`, `polygon` (triangle), `line`, `ellipse`, `ngon`, `star`, `arc` |
| `x`, `y`, `width`, `height` | all except line | the figure's box (top-left corner and size) |
| `transform` | all except circle | rotation angle in degrees around the box centre (line: only in structures that place it) |
| `sides` | ngon | number of corners, 3 or more; default 6 |
| `spikes`, `inner` | star | number of spikes, 3 or more, default 5; inner radius as part of the outer one (0 … 1), default 0.4 |
| `sweep` | arc | length of the arc in degrees, up to 360; default 180 |
| `x1`, `y1`, `x2`, `y2` | line | start and end point |
| `fill`, `opacity` | all except line and arc | colour and opacity (0 … 1) |
| `stroke`, `stroke-width`, `stroke-opacity` | all | outline |
| `stroke-linecap` | line, arc | `butt`, `round`, `square` |
| `id` | all | element id; default `f1`, `f2`, … |

Attributes a shape does not use are ignored, so one file can mix shapes.

### How shapes fit their box

- **rect** fills the box.
- **circle** is the largest circle that fits, centred.
- **polygon** is the largest equilateral triangle that fits, flat side on
  top, point down, centred. In a `grid` it is stretched to fill the whole cell.
- **ellipse** fills the box.
- **ngon** is the largest regular polygon that fits, corner on top, centred.
- **star** is the largest star that fits, spike on top, centred.
- **arc** is an open line on the largest circle that fits, its middle on
  top. It needs a `stroke` to be visible.
- **line** goes from `x1, y1` to `x2, y2` with the structures `random` and
  `lines`. All other structures place it like a box: it is as long as
  `width` (in `grid` and `honeycomb` the cell width), runs through the box
  centre and is turned by `transform`. It needs no `height`.

### Canvas

```json
"canvas": {
  "width": 100, "height": 100,
  "size": ["21in", "21in"],
  "background": { "fill": "white", "opacity": 1, "stroke": "goldenrod",
                  "stroke-opacity": 0.7, "stroke-width": 0.5 },
  "copyright": "© d-j-w, Hamburg 2016",
  "author": "J. Wendt"
}
```

`width`/`height` are the drawing coordinates, `size` the printed size (a
number with an optional unit such as `in`, `cm`, `px`). Computed coordinates
are rounded to 2 decimals, so use a canvas of about 100, not 1. All
keys are optional; the values above are the defaults (no copyright by
default). `author` is stored in the file as `Picture by …`. The copyright is written bottom left with the creation timestamp
appended.

### Structures

The structure decides how many figures there are and where they go. What
it sets wins over the same attributes, and those attributes can be left
out.

| `type` | Keys | Sets |
|---|---|---|
| `random` | `count` (default 50) | nothing, all from `attributes` |
| `grid` | `rows`, `columns`, optional `area` | `x`, `y`, `width`, `height` of each cell, row by row |
| `spiral` | `count`, `rotations`, `length`, optional `centre` | box centre on spiral points, from the middle out |
| `circles` | `rings`, `points_per_ring`, `min_r`, `max_r`, optional `centre` | box centre on ring points, inner ring first |
| `lines` | `count`, `origins`, optional `origin_area`, `target_area` | `x1` … `y2`: lines from a few random start points to random end points |
| `honeycomb` | `rows`, `columns`, optional `area` | `x`, `y`, `width`, `height` of each cell; every second row is shifted. `ngon` with 6 sides fills the cells |
| `wave` | `columns`, `waves`, `amplitude`, optional `rows` (default 1), `area` | box centre on sine lines, `columns` figures per row |
| `sunflower` | `count`, `max_r`, optional `centre` | box centre, evenly spread in a circle, from the middle out |

- `area`, `origin_area`, `target_area`: `[x_min, y_min, x_max, y_max]`,
  default the whole canvas. `centre`: `[x, y]`, default the canvas centre.
- For `spiral`, `circles`, `wave` and `sunflower`, `width` and `height` still
  come from `attributes`.
- In `circles`, `max_r` is a limit the rings do not reach: they start at `min_r` and step by
  `(max_r - min_r) / rings`. 6 rings from 6 to 48 end at 41.
- `lines` needs `shape` to be only `line`.
- `"shuffle": true` on any structure draws the figures in random order.

### Colours and palettes

A colour is `#RRGGBB` or an SVG colour name (`navy`, `goldenrod`, …).

`fill`, `stroke` and the background `fill` can use a **palette reference**
instead of a colour list (with `random_choice` or `fifo_loop`):

| Reference | Colours |
|---|---|
| `{"palette": 533}` | palette 533 from `color-palettes.json` |
| `{"palette": "random"}` | a palette from the file, picked with the seed |
| `{"palette": {"generate": 12}}` | 12 new random colours, made with the seed |
| `{"palette": {"generate": 12, "steps": [13, 17, 23]}}` | same, R/G/B in steps of 13/17/23 |

Add `"take": [start, stop]` to use part of a palette. In the background,
add `"index": n` to take colour `n`; otherwise one is picked with the seed.

```json
"fill":   { "func": "fifo_loop", "input": [{ "palette": 535, "take": [10, 20] }] },
"canvas": { "background": { "fill": { "palette": 824, "index": 0 } } }
```

When the controls are loaded, each reference gets the colours it stands
for (`"colors"` and `"source"`, plus `"chosen"` for a random palette and
`"color"` for the background). Pictures store these, so they keep their colours even if
`color-palettes.json` changes later.

To change the colours of loaded controls, replace the whole reference.
Changing only `palette`, `take` or `index` inside it is an error, because
the stored colours would no longer match:

```python
c['attributes']['fill']['input'] = [{'palette': 1}]
```

Palette functions:

```python
from gp_basics import *

palettes = load_palettes()                 # {number: [colours]}, 776 palettes
get_palette(533)
random_palette(random.Random(1))           # (number, colours)
generate_palette(5, random.Random(), steps=(30, 30, 31))
add_palette(['#112233', 'navy'], 'my-palettes.json')   # own file, returns the number
add_palette(['#112233', 'navy'])           # appends to color-palettes.json
HTML(palette_to_html([1, 2, 533]))         # colour table in the notebook
```

## Working in Python

| Function | Does |
|---|---|
| `load_controls(fname)` | Read, check, add a seed if missing, resolve palettes. |
| `validate_controls(controls)` | Check a controls dict, e.g. after changing it. |
| `resolve_palettes(controls)` | Copy with palette references filled in. |
| `generate_picture(controls)` | The figures as values: `{"tag": "circle", "attrs": {...}}`. |
| `make_picture(controls, created=None, palette_file=None)` | The SVG document as a string. `palette_file`: use your own palette file, also in `load_controls` and `validate_controls`. |
| `save_picture(svg, directory='svg', compressed=False)` | Write the file, return its name. |
| `load_picture_controls(fname)` | Controls stored in a saved `.svg`/`.svgz`. |
| `controls_from_svg(data)` | The same from the bytes of a file. |
| `fixed_values(controls, names)` | Entries that keep the present value of every figure when the seed changes. |

Change controls in Python and check them again:

```python
import copy
c = copy.deepcopy(load_controls('controls_grid.json'))
c['structure'] = {'type': 'random', 'count': 96, 'shuffle': True}
c['attributes']['x'] = {'func': 'random_randint', 'input': [[-20, 100]]}
c['attributes']['y'] = {'func': 'random_randint', 'input': [[-20, 100]]}
c['attributes']['width'] = {'func': 'random_choice', 'input': [[5, 10, 20]]}
c['attributes']['height'] = {'func': 'random_choice', 'input': [[5, 10, 20]]}
validate_controls(c)
svg = make_picture(c)
```

## The notebook

`GPGH02-SVG-Generator.ipynb` walks through the workflow: load a controls
file, change it, show the picture, save it, show the newest saved picture,
make it again from its stored controls, and look at, generate and save
palettes.

There are English notebooks for everyone:

| Notebook | Content |
|---|---|
| `generate-SVG-01.ipynb` | control panel, no code needed: [manual](MANUAL-generate-SVG-01.md) |
| `genpic-app.ipynb` | the same panel as a page without code, for `uv run voila genpic-app.ipynb` and mybinder.org |
| `generate-SVG-02-examples.ipynb` | making pictures in Python, examples |
| `generate-SVG-03-palettes.ipynb` | palettes in Python |

`gp_notebook.py` holds the panel (`studio()`) and the helpers `show`, `example`,
`svg_to_png` and `save_png`.

`binder/` tells mybinder.org which Python and packages to use. After a change of
`uv.lock`, adapt the versions in `binder/requirements.txt`; a test compares them.

## Development

The project grows spec by spec: each feature is described in `specs/`
first, then tested in `tests/`, then built in `gp_basics.py`.

| Spec | Topic |
|---|---|
| `001-controls-and-seeded-random.md` | controls format, seeded random |
| `002-figure-generation.md` | shapes and the box model |
| `003-picture-structures.md` | canvas, structures, saving and remaking pictures |
| `004-palettes.md` | colours and palette references |
| `005-more-shapes-and-structures.md` | ellipse, ngon, star, arc; honeycomb, wave, sunflower; lines in structures |
| `006-interactive-notebook.md` | control panel, notebooks for everyone |

`uv run pytest` runs all tests.

Pictures in `svg/` are not under version control; `examples/` holds a few
older pictures. Pictures made before spec 003 (2016–2018) cannot be made
again with the current code.
