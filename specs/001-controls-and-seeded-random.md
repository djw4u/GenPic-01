# Spec 001 — Controls format and seeded random

Status: implemented

## Purpose

A picture must be reproducible: the same controls file must always produce
the same figures. Today that is impossible, because all random values come
from Python's global `random` module with no seed, and `fifo_loop` changes
the controls while they are being used.

This spec fixes the controls file format and makes every random decision
come from one seeded generator. Everything later (pictures, palettes,
catalogues, mutations) builds on it and can be tested because of it.

## Scope

In scope: the JSON controls style (`generate_figure` and the long function
names in `RM_FUNCTION`).

Not in scope:

- The tuple style (`SVGPicture`, `Figure`, short keys `'ri'`, `'rc'`, …).
  It keeps working unchanged so the notebook still runs. It is replaced in
  spec 003.
- Canvas size, background, number of figures, grid/spiral structures
  (spec 003).
- New attribute functions. Only the five existing ones are covered.

## Controls file format

A controls file is one JSON object:

```json
{
  "format": 1,
  "seed": 20161230,
  "attributes": {
    "shape":  { "func": "random_choice",  "input": [["rect", "circle", "polygon"]] },
    "x":      { "func": "random_randint", "input": [[-20, 160]] },
    "y":      { "func": "random_randint", "input": [[-20, 160]] },
    "height": { "func": "random_choice",  "input": [[10, 15]] },
    "width":  { "func": "random_choice",  "input": [[15, 10]] },
    "fill":   { "func": "random_choice",  "input": [["#9C81A1", "#27C55C"]] }
  }
}
```

| Key | Required | Meaning |
|---|---|---|
| `format` | yes | Format version. Always `1` for this spec. |
| `seed` | no | Integer. If missing, a seed is chosen when the controls are loaded and stored in the loaded controls, so the run can still be repeated. |
| `attributes` | yes | One entry per figure attribute, as in today's `controls_grid.json`. |

Each attribute entry has exactly two keys:

- `func` — one of `random_choice`, `random_randint`, `random_randrange`,
  `random_sample`, `fifo_loop`.
- `input` — a list holding the arguments for that function, in the shape
  each function takes today (one list for all five).

Allowed attribute names:

- always: `shape` (required), `id`, `stroke`, `stroke-opacity`,
  `stroke-width`
- position and size: `x`, `y`, `width`, `height`, `transform`
- lines: `x1`, `x2`, `y1`, `y2`, `stroke-linecap`
- filled shapes: `fill`, `opacity`

Allowed values for `shape`: `rect`, `circle`, `polygon`, `line`.

## Validation

Loading a controls file checks it and raises `ValueError` with a message
naming the attribute and the problem when:

- `format` is missing or not `1`
- `seed` is present but not an integer
- `attributes` is missing or has no `shape` entry
- an attribute name is not in the allowed list (catches typos)
- an entry lacks `func` or `input`, or has other keys
- `func` is not one of the five names
- `input` does not fit the function (for example `random_randint` without
  exactly two integers, or an empty list for `random_choice`)
- `shape` can produce a value outside the four allowed shapes

## Seeded random

- All five functions draw from one `random.Random(seed)` object that is
  passed in. Nothing in the JSON controls path touches the global `random`
  module.
- For each figure, attributes are evaluated in alphabetical order of their
  names, so reformatting or re-saving the file (`save_json` sorts keys)
  does not change the result.
- `fifo_loop` keeps its position in private state. The loaded controls are
  never changed while figures are generated.
- Same controls and same seed give the same figures, as identical strings.
  This is promised for one Python version; Python does not guarantee
  identical `choice`/`randint` sequences across versions.

## Functions

Names are proposals; all live in `gp_basics.py` for now.

| Function | Does |
|---|---|
| `validate_controls(controls)` | Runs the checks above, raises `ValueError`. |
| `load_controls(fname)` | Reads the file, validates it, fills in `seed` if missing, returns the controls. |
| `generate_figures(controls, count)` | Returns `count` figure strings from a fresh generator seeded with `controls["seed"]`. |
| `generate_figure(controls, rng, xmlplus='')` | One figure from an existing generator. Replaces today's `generate_figure(controls)`. |

## Changes to existing files

- `controls_grid.json` is rewritten into the new format (wrapped in
  `attributes`, with `format` and a `seed`).
- `pytest` is added to the dev dependency group; tests go in `tests/`.

## Acceptance tests

1. `generate_figures(c, 50)` called twice on the same loaded controls
   returns two identical lists.
2. Two different seeds return different lists.
3. Loading the same file with its attribute keys in a different order
   gives the same figures.
4. The controls object is equal before and after `generate_figures`
   (also with `fifo_loop` attributes).
5. `fifo_loop` over `[1, 2, 3]` yields `1, 2, 3, 1, 2, …` across figures,
   and starts again at `1` on a second `generate_figures` call.
6. A file without `seed` loads, has an integer `seed` afterwards, and
   regenerating with that seed reproduces the figures.
7. Calling `random.seed(...)` or `random.random()` between two runs does
   not change the result.
8. Every figure string from the rewritten `controls_grid.json` parses as
   XML and is a `rect`, `circle`, `polygon` or `line`.
9. Each validation rule above has one test with a broken file that
   expects `ValueError` and checks that the message names the attribute.
10. The notebook still runs from top to bottom.

## Later changes

- `random_sample` was removed: it returns a list, which no attribute can use.
  Four functions remain.

## Open points

- Circle size: the JSON style uses `height` as radius, the tuple style uses
  half of the larger side. This spec keeps the JSON behaviour; decide in
  spec 002 (figure generation).
- A `constant` function (today written as `random_choice` with one value)
  would make files easier to read. Left out here on purpose.
