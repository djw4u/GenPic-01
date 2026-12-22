# Manual: generate-SVG-01

`generate-SVG-01.py` is the English GenPic notebook. With it you make SVG
pictures from shapes, structures and colours chosen at random, change them,
save them and make them again. This manual shows the way through the notebook.
All settings are explained in [MANUAL.md](MANUAL.md).

## Start

You need [uv](https://docs.astral.sh/uv/) and a copy of this project. In the
project folder:

```sh
uv sync
uv run --with jupytext python -m jupyter lab
```

In the file list, right-click `generate-SVG-01.py` and choose
**Open With → Jupytext Notebook** (or **Notebook**). A double click opens it as plain text.

The file is a notebook stored as text, without pictures. Run the cells from
the top with **Shift+Enter**, or all with **Run → Run All Cells**.

If you prefer an ordinary notebook file, convert it. This creates
`generate-SVG-01.ipynb`, which opens with a double click after `uv run jupyter lab`:

```sh
uvx jupytext --to ipynb generate-SVG-01.py
```

Do not start it with `python generate-SVG-01.py`: that saves a picture but
shows none.

## Your first picture

1. Run the cell under **Import modules**.
2. Under **Load controls**, enter an example file, such as
   `controls_honeycomb.json`, and run the cell.
3. Skip **Adjust controls** for now.
4. Run **Show the picture**.
5. Run **Save the picture to a file**. The picture is now in `svg/`.

*Controls* are the settings of a picture: structure, shapes, colours and a
*seed*. The seed is the number all random choices come from. The same controls
with the same seed give the same picture.

## The parts of the notebook

| Part | What it does | Writes files? |
|---|---|---|
| Import modules | loads GenPic; always run it first | no |
| Load controls | reads an example file | no |
| Adjust controls | new seed, new random colours and background | no |
| Show the picture | draws it; also defines `show`, which later cells need | no |
| Save the picture | writes `svg/pic-<timestamp>.svg` | **yes, a new file each time** |
| Show SVG files | shows the picture saved last, then makes it again from its stored controls | no |
| Examples | all newer shapes and structures; `example` builds controls in a few lines | no |
| Colour palettes | shows palettes, generates new colours | only if you activate the last cell |

"Run All" therefore saves one new picture each time.

## Recipes

Use these in a new cell below **Show the picture**. They all change `controls`.

**Another variant:** change the seed.

```python
controls['seed'] = 42
show(make_picture(controls))
```

**Six variants to choose from:**

```python
from IPython.display import display

for seed in range(1, 7):
    c = copy.deepcopy(controls)
    c['seed'] = seed
    print('seed', seed)
    display(show(make_picture(c), width='300px'))
```

**Other colours:** use a palette by its number.

```python
controls['attributes']['fill'] = {'func': 'random_choice', 'input': [{'palette': 533}]}
validate_controls(controls)
show(make_picture(controls))
```

**Your name on the picture:** the example files contain the author's copyright.
Replace or remove it before you share a picture.

```python
controls['canvas']['copyright'] = '© Your Name 2026'
# del controls['canvas']['copyright']      # or: no text at all
```

The SVG file also contains the invisible text `Picture by J. Wendt`. At
present it can only be changed in the file itself (proposal 1 below).

**Your own picture from scratch:** `example` needs a structure and a few
attributes. Run the cell that defines it first (under **Examples**).

```python
c = example({'type': 'sunflower', 'count': 200, 'max_r': 45}, seed=3,
            shape=['star', 'ellipse'], width=[3, 5], height=[3, 5],
            fill=['navy', 'gold', 'tomato'])
show(make_picture(c))
```

**Keep it:**

```python
fname = save_picture(make_picture(c), directory='my-pictures')
```

**Go on with a saved picture:**

```python
controls = load_picture_controls(fname)
```

## When something goes wrong

| Message | Reason and remedy |
|---|---|
| `NameError: name 'show' is not defined` (or `example`, `controls`) | An earlier cell has not been run. Use **Run → Run All Above Selected Cell**. |
| `ValueError: attribute 'widht': unknown attribute` | The message names the wrong entry; here `width` is misspelt. |
| `ValueError: ... palette reference was changed after its colours were chosen` | Replace the whole colour entry as in the recipe, not only the number in it. |
| `FileNotFoundError: controls_...` | Start JupyterLab in the project folder. |
| `ValueError: ... no GenPic controls found` | The picture was made by an old version and cannot be made again. |
| The file opens as text | Use **Open With**, or convert it (see Start). |
| Arcs or lines are missing | They need a `stroke` colour. |

## Planned improvements

These are **proposals and not built yet**. Details, alternatives and open
questions are in [spec 006](specs/006-interactive-notebook.md).

| Step | Proposal | What you gain |
|---|---|---|
| 1 | Own name as author, no saving with "Run All", own palette file, README, older Python versions | others can start, and their pictures carry their own name |
| 2 | Control panel with menus, sliders, **New picture**, **Save** and **Undo**; the picture follows every change; errors in plain words | no code needed |
| 3 | Contact sheet with nine variants to click, locked attributes, palette browser, opening saved pictures, PNG export, three short notebooks | finding good pictures quickly |
| 4 | Start link for the browser and a page without code | no installation |

The most useful ones are the control panel and the contact sheet. Step 1
should come first, because it is small and removes the obstacles for others.
