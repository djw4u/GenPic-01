# Spec 004 — Palettes

Status: implemented
Builds on: specs 001–003

## Purpose

`color-palettes.json` holds 776 palettes, but a controls file can only use
colours by listing them by hand, and the notebook makes its random colours
in Python before writing them into the controls. This spec lets a controls
file name its colours: a palette from the file by number, a palette picked
at random, or freshly generated random colours, while every picture stays
exactly reproducible.

It also gives the notebook what the roadmap asks for: look at palettes,
pick one, and save a new one.

## The palette file

`color-palettes.json` as it is today:

- keys are palette numbers as strings (`"1"` … `"824"`, with gaps)
- each value is a list of colours
- 772 palettes have 4 or 5 colours; four are larger: 533 (20), 534 (42),
  535 (141, the SVG colour names) and 824 (9, greys)
- one palette per line

A colour is `#RRGGBB` (upper or lower case) or an SVG colour name
(`aliceblue`, `black`, …; the 147 names of SVG 1.1).

## Palette references in controls

Wherever a colour list can stand in a `random_choice` or `fifo_loop`
input, a palette reference can stand instead:

```json
"fill":   { "func": "random_choice", "input": [{ "palette": 533 }] },
"stroke": { "func": "fifo_loop",     "input": [{ "palette": "random" }] }
```

| Reference | Means |
|---|---|
| `{"palette": 533}` | palette 533 from `color-palettes.json` |
| `{"palette": "random"}` | one palette from the file, picked with the controls' seed |
| `{"palette": {"generate": 12}}` | 12 new random colours, made with the seed |
| `{"palette": {"generate": 12, "steps": [13, 17, 23]}}` | same, each of R, G, B taken from `range(0, 255, step)` as the notebook does today; default steps `[1, 1, 1]` |

Optional on every reference: `"take": [start, stop]` uses only that slice
of the palette (for the large palettes).

Only `fill`, `stroke` and `canvas.background.fill` may use references.
A reference in `canvas.background.fill` picks one colour, with the seed,
from the resolved palette (`"index": n` instead takes colour `n`).

## Resolving: colours are stored, not looked up again

When the controls are loaded, each reference gets a `"colors"` key with the
colours it stands for:

```json
{ "palette": "random", "colors": ["#73393B", "#3A3B3B", "#B8A136", "#428F70"],
  "chosen": 1 }
```

- `"chosen"` records the palette number a `"random"` reference picked. Only
  palettes long enough for `take` and `index` are picked.
- `"source"` records the `palette`, `take` and `index` the colours were
  chosen from. If they are changed later while `"colors"` is still there,
  that is a `ValueError`; replace the whole reference to get new colours.
  Pictures saved without `"source"` are used as they are.
- A reference that already has `"colors"` is used as it is and never
  looked up again. So a picture's embedded controls (spec 003) make the
  same picture even if `color-palettes.json` changes later.
- Each reference is resolved with its own generator,
  `random.Random("<seed>:palette:<attribute>")` (`canvas.background.fill`
  for the background), separate from the figure generator. So the result
  does not depend on order or on which other references are already
  resolved, and adding a palette reference does not change how the
  figures are drawn from the seed.
- A background reference also stores the colour it picked as `"color"`.
- `make_picture` and `generate_picture` resolve unresolved references
  themselves (the same way; pass `palette_file` for an own file), so controls changed in the notebook work
  without loading them again; the SVG embeds the resolved controls.

## Validation (added)

`ValueError`, naming the attribute, when:

- a reference is used outside `fill`, `stroke`, `canvas.background.fill`,
  or with a function other than `random_choice` or `fifo_loop`
- the palette number does not exist
- `generate` is not a positive integer, `steps` not three integers 1 … 255
- `take` is not `[start, stop]` with `0 <= start < stop <= len(palette)`
- `"colors"` is present but empty or holds something that is not a colour
- `index` is outside the palette
- no palette is long enough for the `take` or `index` of a `"random"`
  reference
- a resolved reference was changed (see `"source"` above)
- any colour given directly in `fill`, `stroke` or the background is not a
  colour (this is new for hand-written lists too)

## Palette functions

| Function | Does |
|---|---|
| `load_palettes(fname=default)` | All palettes as `{number: colours}`; checks every colour. |
| `get_palette(number)` | One palette (exists today, now with an int key and a clear error). |
| `random_palette(rng, palettes=None, min_colors=1)` | `(number, colours)` of a palette with at least `min_colors` colours, picked with `rng`. |
| `generate_palette(count, rng, steps=(1, 1, 1))` | New random colours as `#RRGGBB`. |
| `add_palette(colors, fname=default)` | Adds a palette under the next free number (highest + 1), keeps one palette per line, returns the number. If writing fails, the old file stays as it was. |
| `palette_to_html(numbers_or_lists)` | An HTML table of colour swatches with their codes, for the notebook. |
| `is_color(value)` | `#RRGGBB` or SVG colour name. |

## Files

- `controls_random.json` uses `{"palette": {"generate": 12, "steps":
  [13, 17, 23]}}` for `fill` and `stroke`, and a background colour from it,
  as the notebook did by hand.
- `controls_spiral.json` uses `{"palette": "random"}`.
- `controls_grid.json`, `controls_circles.json`, `controls_lines.json` stay
  with their hand-written colours.
- Notebook: the hand-made colour cell goes; a new section shows palettes
  (by number, random ones, the ones a picture used) with
  `palette_to_html`, and one cell saves a new palette with `add_palette`.
  The old "RGB colors by random" cells are replaced by
  `palette_to_html(generate_palette(...))`.

## Acceptance tests

1. `{"palette": 3}` resolves to the colours of palette 3; figures only
   use those colours.
2. `"random"` with the same seed picks the same palette; different seeds
   pick different palettes (over a few seeds); `chosen` is set.
3. `generate` with the same seed gives the same colours; with `steps`
   every channel is a multiple of its step.
4. `take` slices the palette.
5. Resolved controls with `"colors"` are not looked up again: a test
   palette file is changed after making a picture, and
   `load_picture_controls` still remakes the identical picture.
6. Adding a palette reference to `fill` does not change the positions and
   sizes of the figures for the same seed.
7. Background reference with and without `index`.
8. `load_palettes` on the real file: 776 palettes, every colour valid.
9. `add_palette` on a copy of the file: new number is highest + 1, file
   still has one palette per line, all old palettes unchanged.
10. `palette_to_html` contains every colour code once per swatch.
11. Each new validation rule has a failing test naming the attribute.
12. All earlier tests pass; example files load and make pictures.
13. The notebook runs from top to bottom.

## Open points

- Palette names or tags (warm, greys, …) instead of numbers.
- Colour schemes computed from one colour (complementary, shades).
- Palette references for `opacity`-like numeric lists are not planned.
