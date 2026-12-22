# Spec 003 — Pictures and structures

Status: implemented
Builds on: spec 001 (controls, seeded random), spec 002 (figures)

## Purpose

Specs 001 and 002 produce single figures. This spec turns one controls
file into a whole SVG picture: a canvas, a background, figures placed by a
structure (random, grid, spiral, circles, lines), and the controls written
into the picture so it can be made again exactly.

With that, the old tuple style (`SVGPicture`, `Figure`, the `'ri'`/`'rc'`
keys) is no longer needed and is removed. The notebook moves to the new
functions.

## Controls file: two new sections

The format stays `1`. Two optional top-level keys are added next to
`seed` and `attributes`:

```json
{
  "format": 1,
  "seed": 20161230,
  "canvas": {
    "width": 100, "height": 100,
    "size": ["21in", "21in"],
    "background": { "fill": "white", "opacity": 1, "stroke": "goldenrod",
                    "stroke-opacity": 0.7, "stroke-width": 0.5 },
    "copyright": "© d-j-w, Hamburg 2016"
  },
  "structure": { "type": "grid", "rows": 12, "columns": 6 },
  "attributes": { "shape": ..., "fill": ..., ... }
}
```

### `canvas`

| Key | Default | Meaning |
|---|---|---|
| `width`, `height` | `100`, `100` | Drawing coordinates (the SVG `viewBox`). |
| `size` | `["21in", "21in"]` | Printed size (SVG `width`/`height`). |
| `background` | as above | Attributes of the background rectangle. Any of the five keys may be left out. |
| `copyright` | none | Small text bottom left. The creation timestamp is appended, as before: `© d-j-w, Hamburg 2016 - 20261115-1712-05123456`. |

A missing `canvas`, or missing keys in it, take the defaults (today's
`PIC_ATTRIBS`).

### `structure`

The structure decides how many figures there are, in which order, and
where they are. It sets some figure attributes; those win over the same
names in `attributes`, and the controls need not contain them.

| `type` | Keys (default) | Places | Sets |
|---|---|---|---|
| `random` | `count` (50) | nothing; all comes from `attributes` | — |
| `grid` | `rows`, `columns`, `area` (whole canvas) | one figure per cell, row by row | `x`, `y`, `width`, `height` |
| `spiral` | `count`, `rotations`, `length`, `centre` (canvas centre) | figures along an Archimedean spiral from the centre out | box centre |
| `circles` | `rings`, `points_per_ring`, `min_r`, `max_r`, `centre` (canvas centre) | figures on rings, inner ring first | box centre |
| `lines` | `count`, `origins`, `origin_area`, `target_area` (whole canvas) | lines from a few random origins to random targets | `x1`, `y1`, `x2`, `y2` |

- `area`, `origin_area`, `target_area` are `[x_min, y_min, x_max, y_max]`.
- **Box centre** means: `width` and `height` still come from `attributes`,
  and `x`, `y` are set so the box is centred on the structure's point.
  So the controls need `width`, `height` but not `x`, `y`.
- `lines` needs `shape` to produce only `line`.
- Spiral and circles points use the existing `spiral_points` and `circles`
  maths. Random points for `lines` come from the seeded generator.
- A missing `structure` means `{"type": "random", "count": 50}`.
- Optional `"shuffle": true` on any structure draws the figures in random
  (seeded) order, as the notebook's "new order of elements" cell did.

## Validation (added)

`validate_controls` raises `ValueError` naming the key when:

- `canvas` or `structure` has an unknown key, or a value of the wrong type
- `canvas.width`/`height` are not positive numbers
- `canvas.size` is not two positive lengths (number, optional SVG unit)
- a background opacity is outside 0 … 1 or its `stroke-width` is negative
- `canvas.copyright` holds characters XML does not allow
- `structure.type` is not one of the five
- counts (`count`, `rows`, `columns`, `rings`, `points_per_ring`,
  `origins`) are not positive integers
- an area is not four numbers with min < max
- `min_r` > `max_r`, or `rotations`/`length` are not positive numbers
- `lines` is used with a shape other than `line`
- `grid`, `spiral` or `circles` is used with shape `line` (a line has no box
  to place)
- the spec 002 "required geometry" check now counts what the structure
  sets: a grid needs no `x`, `y`, `width`, `height` in `attributes`; spiral
  and circles need `width`, `height` but no `x`, `y`; lines needs no
  `x1` … `y2`.

## The SVG file

- Proper SVG 1.1 with the SVG namespace on every element.
- Elements in this order: `<desc>` with `Picture by J. Wendt`, `<desc
  id="genpic-controls">` holding the full controls as JSON (including the
  seed actually used), background `<rect id="bg">`, the figures, then the
  copyright `<text>` if set.
- The creation timestamp is the only part that differs when a picture is
  made again from the same controls.
- Figures get ids `f1`, `f2`, … in drawing order unless the controls give
  an `id`.
- One element per line.

## Functions

| Function | Does |
|---|---|
| `generate_picture(controls)` | Returns the list of figure values (spec 002) in drawing order. Raises `ValueError` when `seed` is missing. |
| `picture_to_svg(controls, figures, created=None)` | Returns the SVG document as a string. `created` is the timestamp for the copyright; `None` means now. |
| `make_picture(controls, created=None)` | `picture_to_svg(controls, generate_picture(controls), created)`. |
| `save_picture(svg, directory='svg', compressed=False)` | Writes `pic-<timestamp>.svg` or `.svgz`, creates the directory, returns the file name. |
| `load_picture_controls(fname)` | Reads the controls back out of a `.svg` or `.svgz` made by this spec and validates them. |

## Removed

`SVGPicture`, `Figure`, `PIC_ATTRIBS`, `jinja2_template`, `LINE_ATTRIBS`,
`FIGURE_ATTRIBS`, `SVG_ATTRIBS`, `fifo_func`, `svg_rotate`,
`create_triangle`, `create_grid`, `get_grid`, `transform_rotate`, the short
keys in `RM_FUNCTION`, and the unused stubs `pic_merger`, `pic_shuffle`.
`jinja2` is dropped from the dependencies (lxml builds the SVG).

The file, gzip, json, colour, palette and coordinate helpers stay.

## Files

- `controls_grid.json` gets `canvas` and a `grid` structure (12 × 6).
- New example controls: `controls_random.json`, `controls_spiral.json`,
  `controls_circles.json`, `controls_lines.json`, one per structure.
- The notebook is rewritten to: load a controls file, change values in
  Python if wanted, show the picture, save it, show a saved picture, and
  the random colour table. The line-construction and reorder cells become
  the `lines` structure and `shuffle`.

## Acceptance tests

1. `make_picture` twice on the same controls with the same `created`
   gives identical strings.
2. `load_picture_controls(save_picture(make_picture(c)))` gives controls
   that make an identical picture (same `created`), for `.svg` and `.svgz`.
3. A file without a seed: the saved picture contains the seed chosen, and
   test 2 still holds.
4. Grid 3 × 2 on a 100 × 60 canvas: 6 figures, boxes are exactly the cells,
   row by row.
5. Grid with `area`: all cells lie inside the area.
6. Spiral and circles: every figure's box centre is a structure point
   (rounded to 2 decimals); counts are right
   (`rings × points_per_ring` for circles).
7. Lines: `count` lines, start points take at most `origins` distinct
   values, all ends inside their areas.
8. Random: `count` figures, values come from `attributes`.
9. `shuffle` keeps the same set of figures but changes the order; same seed
   gives the same order.
10. The SVG parses, root is `{http://www.w3.org/2000/svg}svg`, all
    children are in that namespace, `viewBox` and size match `canvas`.
11. With a copyright set, the text is `<copyright> - <created>`; without
    `created` it contains the current timestamp.
12. Ids are `f1` … `fN` in order; a controls `id` wins.
13. Canvas defaults apply when `canvas` is missing or partial.
14. Each new validation rule has a failing-file test naming the key.
15. The five example controls files load and make valid pictures.
16. Spec 001 and 002 tests still pass.
17. The rewritten notebook runs from top to bottom.

## Open points

- Old pictures in `svg/` store their parameters in the tuple style. They
  cannot be made again with the new code; a converter is not part of this
  spec.
- The structure only sets position and size. Structures that also set
  colour or rotation (for example rotating along the spiral) can come
  later.
