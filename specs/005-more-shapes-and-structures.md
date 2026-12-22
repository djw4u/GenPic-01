# Spec 005 — More shapes and structures

Status: implemented
Builds on: spec 002 (figures), spec 003 (pictures and structures)

## Purpose

Four new shapes, three new structures, and `line` in every structure that
places boxes. The controls format stays `1`: everything is added, and
existing controls give exactly the same pictures as before.

## Shapes

All new shapes use the box of spec 002 (`x`, `y`, `width`, `height`) and
rotate around its centre with `transform`.

| `shape` | SVG | Geometry | Own attribute (default) |
|---|---|---|---|
| `ellipse` | `ellipse` | fills the box | — |
| `ngon` | `polygon` | regular polygon, corner on top, largest that fits, centred | `sides` (6), integer >= 3 |
| `star` | `polygon` | star, spike on top, largest that fits, centred | `spikes` (5), integer >= 3; `inner` (0.4), inner radius / outer radius, above 0, at most 1 |
| `arc` | `path` | open arc on the largest circle in the box, its middle on top | `sweep` (180), degrees above 0, at most 360 |

- `ngon` and `star` get the style attributes of the filled shapes.
- `arc` is a line: it gets the style attributes of `line` and always
  `fill="none"`. Without `stroke` it is invisible.
- `polygon` stays the triangle with its flat side on top.

## Lines in structures

In a structure that places boxes (all except `random` and `lines`), a line
is made from the box: as long as the box is wide, through the box centre,
rotated by `transform`. The rotation is worked into `x1` … `y2`; no
`transform` is written.

- `grid`, `honeycomb`: the box is the cell. A rotated line can reach beyond
  a cell that is not square, as a rotated rect does.
- other structures: `width` is needed, `height` is not (for lines).
- `x1` … `y2` in `attributes` are not needed and have no effect.

This replaces the rule of spec 003 that refused `line` there.

## Structures

| `type` | Keys (default) | Places | Sets |
|---|---|---|---|
| `honeycomb` | `rows`, `columns`, `area` (whole canvas) | one figure per cell, row by row, every second row shifted by half a cell | `x`, `y`, `width`, `height` |
| `wave` | `columns`, `waves`, `amplitude`, `rows` (1), `area` (whole canvas) | `columns` figures per row on a sine line with `waves` periods, first up | box centre |
| `sunflower` | `count`, `max_r`, `centre` (canvas centre) | evenly spread in a circle, from the middle out | box centre |

- Honeycomb cells are the largest that fit the area, centred in it. They are
  `width / sin(60°)` high, so an `ngon` with 6 sides fills the cell and
  shares its edges with the neighbours. Cells that round to 0 are an error.
- Wave rows are evenly spaced in the area. A wave can leave the area when
  `amplitude` is large.
- Sunflower point `i` has radius `max_r · sqrt((i + 0.5) / count)` and angle
  `i ·` golden angle.
- `waves`, `amplitude` and the sunflower's `max_r` must be positive.

## Files

New examples: `controls_honeycomb.json`, `controls_wave.json`,
`controls_sunflower.json`. Tests: `tests/test_shapes_structures.py`.
