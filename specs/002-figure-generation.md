# Spec 002 — Figure generation

Status: implemented
Builds on: spec 001 (controls format and seeded random)

## Purpose

A figure is one SVG shape in a picture. Today the two code paths turn the
same controls into different shapes:

| | JSON style (`generate_figure`) | tuple style (`SVGPicture`) |
|---|---|---|
| circle radius | `height` | half of the larger of `width`, `height` |
| circle centre | `x + r`, `y + r` | `x + r`, `y + r` |
| triangle side | `height` | `height` (width is overwritten) |
| rotation centre | middle of the `x, y, width, height` box | same |

So a circle in the JSON style is twice as big as its box, and neither style
centres a circle in a box that is not square.

This spec defines one geometry for all figures, so a figure always stays
inside the box its controls describe, and makes the result a plain value
that later specs (pictures, mutations) can work with.

## Scope

In scope: the JSON controls path (`generate_figure`, `generate_figures`,
`streamline_attribs`).

Not in scope:

- The tuple style. It keeps its old geometry so the notebook and old
  pictures stay as they are. It is retired in spec 003.
- Placing figures on a canvas, grids, number of figures, ids (spec 003).
- New shapes. Only `rect`, `circle`, `polygon` (triangle) and `line`.

## The box model

Every filled shape (`rect`, `circle`, `polygon`) is described by a box:
`x`, `y` (top-left corner), `width`, `height`. The shape is drawn inside
the box:

- **rect** — fills the box exactly.
- **circle** — the largest circle that fits, centred in the box:
  `r = min(width, height) / 2`, `cx = x + width / 2`, `cy = y + height / 2`.
- **polygon** — an equilateral triangle, flat side on top, point down (as
  today), the largest that fits, centred in the box:
  side `s = min(width, height / sin(60°))`, triangle height
  `h = s · sin(60°)`, top corners at `(x + (width − s)/2, y + (height − h)/2)`
  and that plus `s` horizontally, bottom point centred below.
  Exception: in a `grid` (spec 003) the triangle is stretched to the whole
  cell: top corners in the cell's top corners, point in the middle of its
  bottom edge.

A **line** goes from `(x1, y1)` to `(x2, y2)`. It has no box.

### Rotation

`transform` is an angle in degrees.

- rect and polygon rotate around the box centre `(x + width/2, y + height/2)`.
- circle ignores it (rotating a circle changes nothing).
- line ignores it.
- An angle of `0` writes no `transform` attribute.

## Which SVG attributes each shape gets

| shape | geometry | style |
|---|---|---|
| rect | `x`, `y`, `width`, `height`, `transform` | `fill`, `opacity`, `stroke`, `stroke-opacity`, `stroke-width` |
| circle | `cx`, `cy`, `r` | same as rect |
| polygon | `points`, `transform` | same as rect |
| line | `x1`, `y1`, `x2`, `y2` | `stroke`, `stroke-opacity`, `stroke-width`, `stroke-linecap` |

`id` is passed through for every shape. Controls attributes that do not
belong to the chosen shape are dropped, as today (for example `fill` on a
line), because one controls file can produce several shapes.

## Numbers

- Computed values (`cx`, `cy`, `r`, `points`, rotation centre) are rounded
  to 2 decimals and written without trailing zeros (`5`, `5.5`, `5.25`).
- Values taken straight from the controls are written as they are.

## Result of generating a figure

A figure is a plain value:

```python
{"tag": "circle", "attrs": {"cx": "12.5", "cy": "40", "r": "7.5", "fill": "#27C55C"}}
```

All attribute values are strings. This is easy to compare in tests, store
as JSON, and turn into lxml elements later.

## Validation (added to spec 001's checks)

`validate_controls` also raises `ValueError` naming the attribute when:

- `shape` can produce a filled shape but one of `x`, `y`, `width`, `height`
  is missing
- `shape` can produce `line` but one of `x1`, `y1`, `x2`, `y2` is missing
- `width` or `height` can produce a value that is not a positive number
- `x`, `y`, `x1`, `y1`, `x2`, `y2`, `transform`, `opacity`,
  `stroke-opacity`, `stroke-width` can produce a value that is not a finite
  number (`NaN` and `Infinity` are refused, also in spec 003)
- `opacity` or `stroke-opacity` can produce a value outside 0 … 1
- `stroke-width` can produce a negative number
- `stroke-linecap` can produce something other than `butt`, `round`, `square`
- `id` can produce something that is not a non-empty text allowed in XML

"Can produce" means: one of the listed values (for `random_choice`,
`fifo_loop`) or the range ends (for `random_randint`,
`random_randrange`) breaks the rule.

## Functions

| Function | Does |
|---|---|
| `build_figure(values)` | Takes one figure's chosen values (`{"shape": "rect", "x": 3, ...}`) and returns the figure value above. No randomness; pure geometry. |
| `figure_to_svg(figure)` | Returns the figure as an SVG element string with attributes sorted by name. |
| `generate_figure(controls, rng, fifo_state=None)` | Chooses the values (as in spec 001) and returns `build_figure(values)`. |
| `generate_figures(controls, count)` | Returns a list of `count` figure values. |

`streamline_attribs` and the `xmlplus` argument are removed; `build_figure`
replaces them.

## Acceptance tests

1. rect `x=10 y=20 width=30 height=40` → exactly those four attributes.
2. circle in box `0, 0, 20, 10` → `cx=10 cy=5 r=5`.
3. circle in square box `0, 0, 10, 10` → `cx=5 cy=5 r=5`.
4. triangle in box `0, 0, 10, 100` (tall) → side 10, centred vertically,
   all three points inside the box.
5. triangle in box `0, 0, 100, 10` (wide) → height 10, centred
   horizontally, all three points inside the box.
6. For random boxes (seeded, 200 cases), every circle and triangle lies
   inside its box.
7. rect with `transform=90` in box `0, 0, 10, 20` →
   `transform="rotate(90, 5, 10)"`; with `transform=0` → no `transform`.
8. circle and line never get a `transform`.
9. line gets only line and stroke attributes, no `fill` or `opacity`, even
   when the controls contain them.
10. Numbers: `r` of `2.5` is written `2.5`, `r` of `5.0` is written `5`.
11. `figure_to_svg` output parses as XML, attributes are in name order.
12. The spec 001 tests still pass (adapted to figure values), including
    "same seed → same figures".
13. Each new validation rule has a failing-file test that checks the
    attribute name in the message.
14. The notebook still runs from top to bottom.

## Open points

- Old JSON-style pictures will not be reproduced exactly (circles get
  smaller and centred). There are no saved pictures made with the JSON
  style, so nothing is lost.
- Triangle direction: point down as today. A point-up option, or other
  polygons, can come later as new shapes (done in spec 005).
