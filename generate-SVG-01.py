# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# ## Picture Generator

# %% [markdown]
# GenPic uses standard components and Python modules.
#
# + Data is stored in files
#     + Control parameters (controls) and colour palettes are stored as **JSON**.
#     + Pictures are stored as **SVG/SVGZ**.
#     + Every picture contains its controls including the seed and can be made again exactly from them.
#
# + SVG/XML is created with **lxml**.
#
# + The building blocks are specified in `specs/`, tests are in `tests/`.

# %% [markdown]
# ### Roadmap
#
# 1) First, build good, simple and extensible base modules:
#   + to solve these tasks:
#     * Data storage: files and, as an alternative, a database
#     * Concept and layout of the control parameters
#     * Generating figures and pictures
#     * Managing colour palettes
#     * Managing parameters
#
#   + Structured into functions and objects
#
#   + Clearly structured and documented use of JSON for parameters
#
#   + Use of generics, abstraction ....
#
#   + **Everything well programmed, documented and covered by automated tests.**
#
# 1) Simple notebooks for the workflow:
#   + Choose or create a colour palette
#   + Convenient and flexible SVG generation
#   + Generating HTML catalogues
#   + *Possibly picture mutations etc. from existing pictures:*
#     - e.g. change the order or the figures, mix pictures etc.
#   + Well programmed, documented and covered by automated tests.

# %% [markdown]
# ### Import modules

# %%
import copy
import os

from IPython.display import HTML, SVG

from gp_basics import *

# %% [markdown]
# ## Produce pictures
#
# ### Load controls
# Examples: `controls_grid.json`, `controls_random.json`, `controls_spiral.json`,
# `controls_circles.json`, `controls_lines.json`, `controls_honeycomb.json`,
# `controls_wave.json`, `controls_sunflower.json`

# %%
controls = load_controls('controls_grid.json')
controls['structure']

# %% [markdown]
# ### Adjust controls (optional)
# Change values directly in the dictionary; `validate_controls` checks the result.
# Colours through palette references (see `specs/004-palettes.md`):
# `{"palette": 533}`, `{"palette": "random"}`, `{"palette": {"generate": 12, "steps": [13, 17, 23]}}`,
# optionally with `"take": [start, stop]`.

# %%
controls = copy.deepcopy(controls)
controls['seed'] = random.SystemRandom().randrange(2**32)
controls['attributes']['fill'] = {'func': 'random_choice',
                                  'input': [{'palette': {'generate': 12, 'steps': [13, 17, 23]}}]}
controls['canvas']['background'] = {'fill': {'palette': 'random', 'index': 0}}
# controls['attributes']['stroke'] = {'func': 'fifo_loop', 'input': [{'palette': 533, 'take': [0, 8]}]}
# controls['structure'] = {'type': 'random', 'count': 96}
# controls['structure']['shuffle'] = True

validate_controls(controls)
controls = resolve_palettes(controls)   # makes the chosen colours visible
controls['attributes']['fill']['input'][0]['colors']

# %% [markdown]
# ### Show the picture

# %%
svg = make_picture(controls)

def show(svg, width='600px'):
    root = etree.fromstring(svg.encode())
    root.set('width', width)
    root.attrib.pop('height', None)
    return SVG(etree.tostring(root))

show(svg)

# %% [markdown]
# ### Save the picture to a file

# %%
fname = save_picture(svg, directory='svg', compressed=False)
fname

# %% [markdown]
# #### Show SVG files
# Shows the picture saved last. Pictures made by this version also contain
# their controls, so they can be read back and the picture made again.

# %%
svg_files = sorted(f for f in os.listdir('svg') if f.endswith(('.svg', '.svgz')))

# choose the file to load
f_name = os.path.join('svg', svg_files[-1])
print(f_name, '-', len(svg_files), 'files')

with open(f_name, 'rb') as f:
    data = f.read()
if f_name.endswith('.svgz'):
    data = gzip.decompress(data)
show(data.decode('utf-8'))

# %%
# make the picture again from its stored controls
again = load_picture_controls(fname)
show(make_picture(again))

# %% [markdown]
# ## Examples: new shapes and structures
# Shapes `ellipse`, `ngon`, `star`, `arc`; structures `honeycomb`, `wave`, `sunflower`;
# lines in `grid`, `spiral` and `circles` (see `specs/005-more-shapes-and-structures.md`).
#
# `example` builds controls from a structure and attributes: a list is chosen from at random
# (`random_choice`), a single value is fixed. A different `seed` gives a different picture.
# To save: `save_picture(make_picture(c))`.

# %%
def example(structure, seed=1, background='white', **attributes):
    """Controls from a structure and attributes; stroke_width stands for stroke-width"""
    c = {'format': 1, 'seed': seed, 'structure': structure,
         'canvas': {'background': {'fill': background}}, 'attributes': {}}
    for name, value in attributes.items():
        if not isinstance(value, dict):     # dict: gives func and input itself
            value = {'func': 'random_choice',
                     'input': [value if isinstance(value, list) else [value]]}
        c['attributes'][name.replace('_', '-')] = value
    validate_controls(c)
    return c

warm = ['#264653', '#2A9D8F', '#E9C46A', '#F4A261', '#E76F51']

# %% [markdown]
# ### New shapes
# Row by row: `ellipse`, `ngon`, `star`, `arc`. `arc` is an open line and needs a `stroke`.

# %%
c = example({'type': 'grid', 'rows': 4, 'columns': 4, 'area': [2, 18, 98, 82]},
            shape={'func': 'fifo_loop',
                   'input': [['ellipse'] * 4 + ['ngon'] * 4 + ['star'] * 4 + ['arc'] * 4]},
            sides={'func': 'fifo_loop', 'input': [[3, 5, 6, 8]]},           # ngon: corners
            spikes={'func': 'fifo_loop', 'input': [[4, 5, 7, 12]]},         # star: spikes
            inner={'func': 'fifo_loop', 'input': [[0.3, 0.4, 0.6, 0.8]]},   # star: inner radius
            sweep={'func': 'fifo_loop', 'input': [[90, 180, 270, 360]]},    # arc: degrees
            fill=warm, stroke='#264653', stroke_width=1)
show(make_picture(c))

# %% [markdown]
# ### Structure `honeycomb`
# Honeycomb grid; an `ngon` with 6 sides fills the cells without gaps.

# %%
c = example({'type': 'honeycomb', 'rows': 9, 'columns': 8, 'area': [3, 3, 97, 97]},
            background='#1E1E2A', shape=['ngon', 'ngon', 'ngon', 'star'],
            sides=6, spikes=6, inner=0.55, fill=warm, stroke='#1E1E2A', stroke_width=0.5)
show(make_picture(c))

# %% [markdown]
# ### Structure `wave`
# `columns` figures per row on a sine line with `waves` periods and height `amplitude`.

# %%
c = example({'type': 'wave', 'rows': 7, 'columns': 40, 'waves': 2, 'amplitude': 6},
            shape=['ellipse', 'arc'], width=[3, 5], height=[3, 5], sweep=[180, 270],
            transform=[0, 45, 90, 135], fill=warm, opacity=0.8,
            stroke=warm, stroke_width=0.5, stroke_linecap='round')
show(make_picture(c))

# %% [markdown]
# ### Structure `sunflower`
# Evenly spread in a circle, like sunflower seeds.

# %%
c = example({'type': 'sunflower', 'count': 300, 'max_r': 46},
            background='#14213D', shape=['star', 'ngon'], sides=[5, 6], spikes=[5, 8],
            width=[3, 4, 5], height=[3, 4, 5], transform=[0, 30, 60],
            fill=['#FCA311', '#FFD166', '#E85D04', '#FFF1C1'])
show(make_picture(c))

# %% [markdown]
# ### Lines in `grid`, `spiral` and `circles`
# `width` is the length (in `grid` the cell width), `transform` turns the line around its middle.

# %%
c = example({'type': 'grid', 'rows': 14, 'columns': 14},
            shape='line', transform=[45, 135], stroke=warm, stroke_width=0.8, stroke_linecap='round')
show(make_picture(c))

# %%
c = example({'type': 'spiral', 'count': 160, 'rotations': 5, 'length': 47},
            shape='line', width=[4, 7], transform=[0, 45, 90, 135],
            stroke=warm, stroke_width=0.8, stroke_linecap='round')
show(make_picture(c))

# %%
c = example({'type': 'circles', 'rings': 7, 'points_per_ring': 28, 'min_r': 8, 'max_r': 50},
            shape='line', width=[4, 6], transform=[0, 45, 90, 135],
            stroke=warm, stroke_width=0.8, stroke_linecap='round')
show(make_picture(c))

# %% [markdown]
# ### Example files
# Load `controls_honeycomb.json`, `controls_wave.json` or `controls_sunflower.json`.

# %%
c = load_controls('controls_sunflower.json')
show(make_picture(c))

# %% [markdown]
# ## Colour palettes
# `color-palettes.json` holds the palettes, numbered (with gaps).

# %%
palettes = load_palettes()
print(len(palettes), 'palettes, numbers', min(palettes), '...', max(palettes))
HTML(palette_to_html([1, 2, 3, 533, 824]))

# %% [markdown]
# #### Random palettes from the file

# %%
rng = random.Random()
HTML(palette_to_html([random_palette(rng, palettes)[0] for _ in range(8)]))

# %% [markdown]
# #### Generate new colours (formerly "RGB Colors by random")

# %%
new_colors = generate_palette(5, random.Random(), steps=(30, 30, 31))
HTML(palette_to_html([new_colors]))

# %% [markdown]
# #### Colours of the current picture

# %%
used = [e['input'][0]['colors'] for e in controls['attributes'].values()
        if isinstance(e['input'][0], dict)]
HTML(palette_to_html(used))

# %% [markdown]
# #### Save a palette
# Appends `new_colors` to `color-palettes.json` under the next free number.

# %%
# number = add_palette(new_colors)
# number
