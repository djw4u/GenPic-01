"""Control panel and helpers for the GenPic notebooks (spec 006).

The first part works on controls only and knows no widgets. The second part,
class Studio, is the panel: it shows the controls and calls the first part.
"""
import base64
import copy
import glob
import html
import json
import os
import random
import time
from datetime import datetime

import ipywidgets as w
from IPython.display import SVG, display
from lxml import etree

import gp_basics as gp

__all__ = ['studio', 'show', 'example', 'example_files', 'svg_to_png', 'save_png']

OWN_PALETTES = 'my-palettes.json'       # in the folder of the notebook

##########################################################
#------------------- helpers for cells ------------------#
##########################################################
def show(svg, width='600px'):
    """The picture as output of a notebook cell"""
    root = etree.fromstring(svg.encode())
    root.set('width', width)
    root.attrib.pop('height', None)
    return SVG(etree.tostring(root))


def example(structure, seed=1, background='white', **attributes):
    """Controls from a structure and attributes; stroke_width stands for
    stroke-width. A list is chosen from at random, a single value is fixed."""
    c = {'format': 1, 'seed': seed, 'structure': structure,
         'canvas': {'background': {'fill': background}}, 'attributes': {}}
    for name, value in attributes.items():
        if not isinstance(value, dict):     # dict: gives func and input itself
            value = _choice(value if isinstance(value, list) else [value])
        c['attributes'][name.replace('_', '-')] = value
    gp.validate_controls(c)
    return c


def example_files():
    """{'grid': '/path/controls_grid.json', ...}"""
    paths = sorted(glob.glob(os.path.join(gp.MODULE_DIR, 'controls_*.json')))
    return {os.path.basename(p)[len('controls_'):-len('.json')]: p for p in paths}


def svg_to_png(svg, width=2000):
    """PNG bytes of a picture, width in pixels"""
    try:
        import resvg_py
    except ImportError:
        raise ValueError('PNG needs the package resvg-py, run: uv sync') from None
    root = etree.fromstring(svg.encode())
    _, _, vw, vh = (float(v) for v in root.get('viewBox').split())
    root.set('width', str(width))
    root.set('height', str(max(1, round(width * vh / vw))))
    return bytes(resvg_py.svg_to_bytes(svg_string=etree.tostring(root).decode()))


def save_png(svg, directory='svg', width=2000):
    """Write pic-<timestamp>.png, return the file name"""
    data = svg_to_png(svg, width)
    os.makedirs(directory, exist_ok=True)
    fname = os.path.join(directory, 'pic-' + gp.timestamp() + '.png')
    with open(fname, 'wb') as f:
        f.write(data)
    return fname


##########################################################
#--------------- changing controls (no widgets) ---------#
##########################################################
# All functions return changed copies.

# what a structure starts with; lengths are for a canvas of 100
STRUCTURE_START = {
    'random': {'count': 80},
    'grid': {'rows': 10, 'columns': 10},
    'spiral': {'count': 150, 'rotations': 4, 'length': 48},
    'circles': {'rings': 6, 'points_per_ring': 24, 'min_r': 6, 'max_r': 48},
    'lines': {'count': 300, 'origins': 8},
    'honeycomb': {'rows': 10, 'columns': 9},
    'wave': {'rows': 7, 'columns': 40, 'waves': 2, 'amplitude': 6},
    'sunflower': {'count': 300, 'max_r': 46},
}
# slider: smallest, largest, step
STRUCTURE_RANGES = {
    'count': (1, 500, 1), 'rows': (1, 60, 1), 'columns': (1, 60, 1),
    'rings': (1, 30, 1), 'points_per_ring': (1, 80, 1), 'origins': (1, 50, 1),
    'rotations': (0.25, 20, 0.25), 'waves': (0.25, 12, 0.25),
    'length': (0.5, 100, 0.5), 'min_r': (0, 100, 0.5), 'max_r': (0.5, 100, 0.5),
    'amplitude': (0.5, 50, 0.5),
}
OPTIONAL_KEYS = {'random': {'count': gp.DEFAULT_STRUCTURE['count']}, 'wave': {'rows': 1}}
ATTRIBUTE_RANGES = {
    'width': (0.5, 40, 0.5), 'height': (0.5, 40, 0.5), 'transform': (0, 360, 15),
    'sides': (3, 12, 1), 'spikes': (3, 16, 1), 'inner': (0.05, 1, 0.05),
    'sweep': (15, 360, 15), 'opacity': (0, 1, 0.05), 'stroke-width': (0, 5, 0.1),
}
SCALED = ('length', 'min_r', 'max_r', 'amplitude', 'width', 'height')
OPEN_SHAPES = {'line', 'arc'}           # drawn with the outline only
CELL_KINDS = ('grid', 'honeycomb')      # these set width and height
DARK = '#264653'


def _number(v):
    """Whole numbers as int, others without rounding noise"""
    v = round(float(v), 4)
    return int(v) if v.is_integer() else v


def _choice(values):
    return {'func': 'random_choice', 'input': [list(values)]}


def range_entry(lo, hi, step):
    """Entry that chooses from lo, lo + step, ... hi"""
    n = int(round((hi - lo) / step))
    return _choice(_number(lo + i * step) for i in range(n + 1))


def _canvas_size(controls):
    canvas = controls.get('canvas', {})
    return tuple(canvas.get(k, gp.CANVAS_DEFAULTS[k]) for k in ('width', 'height'))


def _structure(controls):
    return controls.get('structure', gp.DEFAULT_STRUCTURE)


def _shapes(controls):
    """The shapes that can occur, in the order of FIGURES"""
    chosen = controls['attributes']['shape']['input'][0]
    return [s for s in gp.FIGURES if s in chosen]


def _scaled(name, limits, controls):
    lo, hi, step = limits
    if name in SCALED:
        size = max(_canvas_size(controls)) / 100
        lo, hi, step = lo * size, hi * size, step * size
    return lo, hi, step


def _widened(limits, *values):
    """Limits that also hold the values in use"""
    lo, hi, step = limits
    if max(values) > hi:
        hi = 2 * max(values)
    return _number(min(lo, *values)), _number(hi), step


def structure_fields(controls):
    """[(key, lowest, highest, step, value)] of the structure's numbers"""
    structure = _structure(controls)
    kind = structure['type']
    values = {**OPTIONAL_KEYS.get(kind, {}), **structure}
    return [(k, *_widened(_scaled(k, limits, controls), values[k]), values[k])
            for k, limits in STRUCTURE_RANGES.items() if k in values]


def attribute_fields(controls):
    """[(name, lowest, highest, step, (min, max))] that matter for the picture"""
    shapes, kind = set(_shapes(controls)), _structure(controls)['type']
    has_points = kind in ('random', 'lines')        # lines given by x1 ... y2
    boxes = shapes - {'line'} if has_points else shapes
    names = []
    if kind not in CELL_KINDS and boxes:
        names.append('width')
        if shapes - {'line'}:
            names.append('height')
    if boxes - {'circle'}:
        names.append('transform')
    names += [n for n, shape in (('sides', 'ngon'), ('spikes', 'star'),
                                 ('inner', 'star'), ('sweep', 'arc')) if shape in shapes]
    if shapes - OPEN_SHAPES:
        names.append('opacity')
    names.append('stroke-width')
    fields = []
    for name in names:
        value = _attribute_range(controls, name)
        fields.append((name, *_widened(_scaled(name, ATTRIBUTE_RANGES[name], controls),
                                       *value), value))
    return fields


def _attribute_range(controls, name):
    entry = controls['attributes'].get(name)
    if entry:
        values = gp._possible_values(entry)
        return min(values), max(values)
    v = {**gp.SHAPE_DEFAULTS, 'transform': 0, 'opacity': 1,
         'stroke-width': 1 if 'stroke' in controls['attributes'] else 0}[name]
    return v, v


def _complete(controls):
    """Add what the structure and the shapes need (changes controls)"""
    a, kind = controls['attributes'], _structure(controls)['type']
    cw, ch = _canvas_size(controls)
    shapes = set(_shapes(controls))
    if kind == 'random':
        spots = {n: size for n, size in (('x', cw), ('y', ch)) if shapes - {'line'}}
        if 'line' in shapes:
            spots.update(x1=cw, y1=ch, x2=cw, y2=ch)
        for name, size in spots.items():
            a.setdefault(name, range_entry(0, _number(size), size / 100))
    if kind not in CELL_KINDS + ('lines',):
        size = max(cw, ch) / 100
        for name in ('width', 'height'):
            a.setdefault(name, _choice(_number(v * size) for v in (3, 5, 7)))
    if shapes - OPEN_SHAPES and 'fill' not in a:
        a['fill'] = copy.deepcopy(a.get('stroke', _choice([DARK])))
    outline = 'stroke-width' in a and _attribute_range(controls, 'stroke-width')[1] > 0
    if 'stroke' not in a and (shapes & OPEN_SHAPES or outline):
        a['stroke'] = copy.deepcopy(a['fill']) if shapes & OPEN_SHAPES and 'fill' in a \
            else _choice([DARK])
        a.setdefault('stroke-width', _choice([0.6]))
    return controls


def with_structure(controls, kind):
    """Another structure with start values, everything it needs is added"""
    c = copy.deepcopy(controls)
    size = min(_canvas_size(c)) / 100
    new = {'type': kind}
    for key, v in STRUCTURE_START[kind].items():
        new[key] = _number(v * size) if key in SCALED else v
    if 'shuffle' in _structure(c):
        new['shuffle'] = c['structure']['shuffle']
    c['structure'] = new
    if kind == 'lines':
        c['attributes']['shape'] = _choice(['line'])
    return _complete(c)


def with_structure_value(controls, key, value):
    c = copy.deepcopy(controls)
    c['structure'] = {**_structure(c), key: value}
    return c


def with_shapes(controls, shapes):
    c = copy.deepcopy(controls)
    c['attributes']['shape'] = _choice(shapes)
    return _complete(c) if shapes else c


def with_range(controls, name, lo, hi):
    c = copy.deepcopy(controls)
    step = _scaled(name, ATTRIBUTE_RANGES[name], c)[2]
    c['attributes'][name] = range_entry(lo, hi, step)
    return _complete(c)


def with_colours(controls, name, colours):
    """colours: list of colours or palette reference; name: fill or stroke"""
    c = copy.deepcopy(controls)
    a = c['attributes']
    func = a[name]['func'] if name in a else 'random_choice'
    a[name] = {'func': func if func == 'fifo_loop' else 'random_choice',
               'input': [colours]}
    if name == 'stroke' and _attribute_range(c, 'stroke-width')[1] == 0:
        a['stroke-width'] = _choice([0.6])      # otherwise it stays invisible
    return gp.resolve_palettes(c)


def with_background(controls, colour):
    c = copy.deepcopy(controls)
    c.setdefault('canvas', {}).setdefault('background', {})['fill'] = colour
    return c


def with_author(controls, author):
    """Name in the picture and in a new copyright text"""
    c = copy.deepcopy(controls)
    canvas = c.setdefault('canvas', {})
    canvas['author'] = author
    canvas['copyright'] = '© {} {}'.format(author, datetime.now().year)
    return c


def with_copyright(controls, text):
    c = copy.deepcopy(controls)
    canvas = c.setdefault('canvas', {})
    canvas['copyright'] = text
    if not text:
        del canvas['copyright']
    return c


def with_seed(controls, seed, keep=()):
    """Another seed. Palettes that are chosen or made at random are chosen
    again, except for the names in keep (fill, stroke, background)."""
    c = copy.deepcopy(controls)
    c['seed'] = seed
    refs = {n: c['attributes'][n]['input'][0] for n in gp.COLOR_ATTRIBUTES
            if n in c['attributes']}
    refs['background'] = c.get('canvas', {}).get('background', {}).get('fill')
    for name, ref in refs.items():
        if name in keep or not gp._is_ref(ref):
            continue
        ref.pop('color', None)
        if not gp._is_int(ref['palette']):
            for key in ('colors', 'chosen', 'source'):
                ref.pop(key, None)
    return gp.resolve_palettes(c)


def colours_of(controls, name):
    """The colours in use for fill or stroke, each one once"""
    entry = controls['attributes'].get(name)
    if not entry:
        return []
    first = entry['input'][0]
    return list(dict.fromkeys(first['colors'] if gp._is_ref(first) else first))


def background_of(controls):
    fill = controls.get('canvas', {}).get('background', {}).get(
        'fill', gp.CANVAS_DEFAULTS['background']['fill'])
    return fill['color'] if gp._is_ref(fill) else fill


# attributes that can be kept together while the seed changes
KEEP = {
    'Colours': ('fill', 'stroke', 'background'),
    'Shapes': ('shape', 'sides', 'spikes', 'inner', 'sweep'),
    'Sizes and rotation': ('width', 'height', 'transform'),
    'Lines and opacity': ('opacity', 'stroke-opacity', 'stroke-width', 'stroke-linecap'),
    'Positions': ('x', 'y', 'x1', 'y1', 'x2', 'y2'),
}


def with_kept(controls, kept):
    """Controls in which the kept entries replace the rules"""
    c = copy.deepcopy(controls)
    c['attributes'].update(copy.deepcopy(kept))
    return c


def variation(controls, kept, seed, names):
    """(controls, kept) for another seed. Every figure keeps its present value
    of the attributes in names; the others are chosen again."""
    kept = gp.fixed_values(with_kept(controls, kept),
                           [n for n in names if n in controls['attributes']])
    return with_seed(controls, seed, keep=names), kept


def new_seeds(count):
    """Different seeds, short enough to write down"""
    return random.SystemRandom().sample(range(1, 1000000), count)


##########################################################
#------------------------- panel ------------------------#
##########################################################
SHAPE_LABELS = {'polygon': 'triangle', 'ngon': 'polygon'}
LABELS = {'points_per_ring': 'per ring', 'min_r': 'inner radius', 'max_r': 'outer radius',
          'transform': 'rotation (°)', 'inner': 'star depth', 'sweep': 'arc length (°)',
          'stroke-width': 'outline width'}
PALETTES_PER_PAGE = 8
MANY_COLOURS = 20       # the right end of the filter also means "or more"
STYLE = {'description_width': '110px'}


def _digits(step):
    for digits in range(2):
        if isinstance(_number(step * 10 ** digits), int):
            return '.{}f'.format(digits)
    return '.2f'


def _data_uri(data, mime):
    return 'data:{};base64,{}'.format(mime, base64.b64encode(data).decode())


def _image(svg, style):
    # as an image, so that ids and styles of several pictures do not mix
    return '<img alt="GenPic picture" style="{}" src="{}">'.format(
        style, _data_uri(svg.encode(), 'image/svg+xml'))


def _stripe(colours, label=''):
    cells = ''.join('<span title="{0}" style="flex:1;background:{0}"></span>'.format(c)
                    for c in colours[:40])
    return ('<div style="display:flex;align-items:center;height:26px">'
            '<span style="width:38px">{}</span><span style="display:flex;flex:1;'
            'height:22px;border:1px solid #888">{}</span></div>').format(label, cells)


class Studio:
    """The control panel. controls: the present controls, svg: the last valid
    picture. Every change goes through _change, so that it can be undone."""

    def __init__(self, example='honeycomb', author=None, directory='svg',
                 own_palettes=OWN_PALETTES, web=False):
        files = example_files()
        if example not in files:
            raise ValueError('example: must be one of {}'.format(', '.join(files)))
        self._files = files
        self._web = web             # on a web page: downloads instead of files
        self._own_palettes = own_palettes
        self._author = author       # chosen name; None: as in the controls
        self._history = []
        self._last = (None, 0)
        self._busy = False
        self._sheet = []
        self._page = 0
        self.svg = ''
        self.sliders, self.ranges = {}, {}
        self.use_buttons, self.palette_rows, self.take_buttons = [], [], []
        self._build(example, directory)
        self._state = (self._load(example), {})
        self._draw()
        self._show_state()
        self._show_palettes()

    @property
    def controls(self):
        """A copy of the controls of the picture"""
        return with_kept(*self._state)

    def _ipython_display_(self):
        display(self.view)

    # ---- building the widgets
    def _build(self, example, directory):
        def button(text, action, icon='', style='', **kw):
            b = w.Button(description=text, icon=icon, button_style=style, **kw)
            b.on_click(lambda _: action())
            return b

        def text(label, action, **kw):
            t = w.Text(description=label, style=STYLE, continuous_update=False,
                       layout={'width': '98%'}, **kw)
            t.observe(lambda ch: self._quiet(action, ch['new']), 'value')
            return t

        def on(widget, action):
            widget.observe(lambda ch: self._quiet(action, ch['new']), 'value')
            return widget

        # structure
        self.example = on(w.Dropdown(description='Example', options=list(self._files),
                                     value=example, style=STYLE), self._choose_example)
        self.kind = on(w.Dropdown(description='Structure', style=STYLE,
                                  options=list(STRUCTURE_START)),
                       lambda v: self._change(lambda c, k: (with_structure(c, v), self._without(
                           k, 'shape') if v == 'lines' else k), rebuild=True))
        self.shuffle = on(w.Checkbox(description='draw in random order', indent=False),
                          lambda v: self._edit(with_structure_value, 'shuffle', v))
        self._slider_box = w.VBox()
        # shapes
        self.shapes = {s: on(w.Checkbox(description=SHAPE_LABELS.get(s, s), indent=False,
                                        layout={'width': '95px'}),
                             lambda v: self._choose_shapes()) for s in gp.FIGURES}
        self._range_box = w.VBox()
        # colours
        self.target = on(w.ToggleButtons(options=[('Fill', 'fill'), ('Outline', 'stroke')],
                                         style={'button_width': '90px'}),
                         lambda v: self._show_state())
        self._colours = w.HTML(layout={'width': '98%'})
        self.background = on(w.ColorPicker(description='Background', style=STYLE),
                             lambda v: self._edit(with_background, v))
        self.random_count = w.BoundedIntText(description='colours', value=5, min=1, max=40,
                                             layout={'width': '150px'})
        self.random_button = button('New random colours', self._random_colours, 'random',
                                    layout={'width': 'max-content'})
        self.keep_palette_button = button('Add to my palettes', self._keep_palette, 'plus',
                                          layout={'width': 'max-content'})
        self.each = on(w.Checkbox(description='another palette for every new picture',
                                  indent=False), self._choose_each)
        self.source = on(w.Dropdown(description='Palettes', style=STYLE, options=[
            ('supplied', 'supplied'), ('my palettes', 'own')]), lambda v: self._first_page())
        self.colour_count = on(w.IntRangeSlider(description='with colours', style=STYLE, min=1,
                                                max=MANY_COLOURS, value=(1, MANY_COLOURS)),
                               lambda v: self._first_page())
        self._palette_box = w.VBox()
        small = {'width': '40px'}
        self.previous_button = button('', lambda: self._turn_page(-1), 'chevron-left',
                                      layout=small, tooltip='previous palettes')
        self.next_button = button('', lambda: self._turn_page(1), 'chevron-right',
                                  layout=small, tooltip='next palettes')
        self._page_label = w.Label()
        # variants
        self.sheet_button = button('Show nine variants', self._make_sheet, 'th', 'primary')
        self._sheet_box = w.GridBox(layout={'grid_template_columns': 'repeat(3, 1fr)',
                                            'grid_gap': '6px', 'width': '98%'})
        # save and open
        self.author = text('Author', self._choose_author)
        self.copyright = text('Copyright', lambda v: self._edit(with_copyright, v))
        self.folder = w.Text(description='Folder', value=directory, style=STYLE,
                             layout={'width': '98%', 'display': 'none' if self._web else ''})
        self.png_width = w.BoundedIntText(description='PNG width', value=2000, min=50,
                                          max=10000, style=STYLE)
        self.upload = on(w.FileUpload(description='Open a picture', accept='.svg,.svgz'),
                         self._uploaded)
        self.show_controls = on(w.ToggleButton(description='Show controls', icon='code'),
                                lambda v: self._show_controls())
        self.controls_text = w.Textarea(layout={'width': '98%', 'height': '260px',
                                                'display': 'none'})
        # beside the picture
        self.seed = on(w.IntText(description='Seed', continuous_update=False,
                                 style={'description_width': '40px'},
                                 layout={'width': '150px'}), self._choose_seed)
        self.new_button = button('New picture', lambda: self._choose_seed(new_seeds(1)[0]),
                                 'refresh', 'primary')
        self.undo_button = button('Undo', self._undo, 'undo', disabled=True)
        self.save_button = button('Save SVG', lambda: self._save('svg'), 'download', 'success')
        self.png_button = button('Save PNG', lambda: self._save('png'), 'download')
        self.keep = {name: w.Checkbox(description=name, indent=False,
                                      layout={'width': 'max-content',
                                              'margin': '0 14px 0 0'}) for name in KEEP}
        self.message = w.HTML()
        self._picture = w.HTML(layout={'width': '98%'})

        row = {'flex_flow': 'row wrap', 'align_items': 'center'}
        pages = (
            ('Structure', [self.example, self.kind, self._slider_box, self.shuffle]),
            ('Shapes', [w.HBox(list(self.shapes.values()), layout=row), self._range_box]),
            ('Colours', [self.target, self._colours,
                         w.HBox([self.random_button, self.random_count], layout=row),
                         w.HBox([self.keep_palette_button, self.each], layout=row),
                         self.source, self.colour_count, self._palette_box,
                         w.HBox([self.previous_button, self._page_label, self.next_button]),
                         self.background]),
            ('Variants', [w.HTML('Nine pictures with other seeds. What is ticked under '
                                 '<b>Keep</b> stays as it is.'),
                          self.sheet_button, self._sheet_box]),
            ('Save & open', [self.author, self.copyright, self.folder, self.png_width,
                             w.HTML('Go on with a saved picture:'), self.upload,
                             self.show_controls, self.controls_text]),
        )
        tabs = w.Tab([w.VBox(widgets) for _, widgets in pages],
                     layout={'flex': '1 1 430px', 'min_width': '340px', 'max_width': '560px'})
        for i, (title, _) in enumerate(pages):
            tabs.set_title(i, title)
        self.view = w.HBox([tabs, w.VBox([
            w.HBox([self.new_button, self.seed, self.undo_button], layout=row),
            w.HBox([w.Label('Keep:')] + list(self.keep.values()), layout=row),
            self._picture, self.message,
            w.HBox([self.save_button, self.png_button], layout=row),
        ], layout={'flex': '1 1 420px', 'min_width': '320px', 'max_width': '720px'})],
            layout={'flex_flow': 'row wrap', 'width': '100%'})

    # ---- changing the state
    def _quiet(self, action, value):
        """Run action, but not while the panel itself sets its widgets"""
        if not self._busy:
            action(value)

    def _change(self, edit, key=None, rebuild=False):
        """Replace the state by edit(controls, kept). Quick changes with the
        same key, as from dragging a slider, are one step for Undo."""
        try:
            new = edit(*self._state)
        except ValueError as e:
            self._say(e)
            return
        now = time.monotonic()
        if key is None or key != self._last[0] or now - self._last[1] > 1:
            self._history.append(self._state)
            del self._history[:-100]
        self._last = (key, now)
        self._state = new
        self._draw()
        if rebuild:
            self._show_state()

    def _edit(self, function, *args, key=None, rebuild=False):
        """Change only the controls with one of the with_... functions"""
        self._change(lambda c, kept: (function(c, *args), kept), key, rebuild)

    @staticmethod
    def _without(kept, *names):
        return {n: e for n, e in kept.items() if n not in names}

    def _undo(self):
        if self._history:
            self._state = self._history.pop()
            self._last = (None, 0)
            self._draw()
            self._show_state()

    def _kept_names(self):
        return [n for group, box in self.keep.items() if box.value for n in KEEP[group]]

    def _load(self, name):
        return self._named(gp.load_controls(self._files[name]))

    def _named(self, controls):
        return controls if self._author is None else with_author(controls, self._author)

    def _choose_example(self, name):
        self._change(lambda c, kept: (self._load(name), {}), rebuild=True)

    def _choose_shapes(self):
        shapes = [s for s, box in self.shapes.items() if box.value]
        self._change(lambda c, kept: (with_shapes(c, shapes), self._without(kept, 'shape')),
                     rebuild=bool(shapes))

    def _choose_range(self, name, value):
        lo, hi = (_number(v) for v in value)
        self._change(lambda c, kept: (with_range(c, name, lo, hi),
                                      self._without(kept, name)), key=name)

    def _choose_colours(self, colours):
        name = self.target.value
        self._change(lambda c, kept: (with_colours(c, name, colours),
                                      self._without(kept, name)), rebuild=True)

    def _random_colours(self):
        self._choose_colours(gp.generate_palette(self.random_count.value,
                                                 random.SystemRandom()))

    def _choose_each(self, on):
        first = self._state[0]['attributes'].get(self.target.value, _choice([DARK]))['input'][0]
        if on:
            self._choose_colours({'palette': 'random'})
        elif gp._is_ref(first) and first['palette'] == 'random':
            # the palette of the present picture stays
            self._choose_colours({**{k: first[k] for k in ('take',) if k in first},
                                  'palette': first['chosen']})

    def _choose_author(self, name):
        self._author = name
        self._edit(with_author, name, rebuild=True)

    def _choose_seed(self, seed):
        self._change(lambda c, kept: variation(c, kept, seed, self._kept_names()),
                     rebuild=True)

    def _make_sheet(self):
        self._sheet, self.take_buttons, cells = [], [], []
        try:
            for i, seed in enumerate(new_seeds(9)):
                state = variation(*self._state, seed, self._kept_names())
                svg = gp.make_picture(with_kept(*state))
                take = w.Button(description='Take {}'.format(i + 1),
                                layout={'width': '98%'}, tooltip='seed {}'.format(seed))
                take.on_click(lambda _, state=state: self._change(
                    lambda c, kept: state, rebuild=True))
                self._sheet.append(state)
                self.take_buttons.append(take)
                cells.append(w.VBox([w.HTML(_image(svg, 'width:100%')), take]))
        except ValueError as e:
            self._say(e)
        self._sheet_box.children = cells

    # ---- palettes
    def _palettes(self):
        """[(number, colours)] that pass the filter"""
        if self.source.value == 'supplied':
            palettes = gp.load_palettes()
        elif os.path.exists(self._own_palettes):
            palettes = gp.load_palettes(self._own_palettes)
        else:
            palettes = {}
        lo, hi = self.colour_count.value
        return [(n, c) for n, c in sorted(palettes.items())
                if lo <= len(c) and (len(c) <= hi or hi == MANY_COLOURS)]

    def _first_page(self):
        self._page = 0
        self._show_palettes()

    def _turn_page(self, step):
        self._page += step
        self._show_palettes()

    def _show_palettes(self):
        try:
            palettes = self._palettes()
        except (ValueError, OSError) as e:
            self._say(e)
            palettes = []
        start = self._page * PALETTES_PER_PAGE
        self.palette_rows = palettes[start:start + PALETTES_PER_PAGE]
        self.use_buttons, rows = [], []
        for number, colours in self.palette_rows:
            use = w.Button(description='Use', layout={'width': '60px'})
            # own palettes as plain colours: their file is not part of GenPic
            choice = {'palette': number} if self.source.value == 'supplied' else colours
            use.on_click(lambda _, choice=choice: self._choose_colours(choice))
            self.use_buttons.append(use)
            rows.append(w.HBox([w.HTML(_stripe(colours, number), layout={'flex': '1'}), use]))
        self._palette_box.children = rows or [w.Label('No palettes here yet.')]
        end = start + len(self.palette_rows)
        self._page_label.value = '{} – {} of {}'.format(min(start + 1, end), end, len(palettes))
        self.previous_button.disabled = self._page == 0
        self.next_button.disabled = end >= len(palettes)

    def _keep_palette(self):
        colours = colours_of(self._state[0], self.target.value)
        try:
            number = gp.add_palette(colours, self._own_palettes)
        except (ValueError, OSError) as e:
            self._say(e)
            return
        self._show_palettes()
        self._say('Added as number {} to {}.'.format(
            number, 'my palettes, until this page is closed' if self._web
            else self._own_palettes), 'good')

    # ---- files
    def _save(self, kind):
        """Write the picture into the folder; on a web page only offer it"""
        mime = {'svg': 'image/svg+xml', 'png': 'image/png'}[kind]
        try:
            if self._web:
                fname = 'pic-{}.{}'.format(gp.timestamp(), kind)
                data = self.svg.encode() if kind == 'svg' else svg_to_png(
                    self.svg, self.png_width.value)
            else:
                fname = gp.save_picture(self.svg, self.folder.value) if kind == 'svg' \
                    else save_png(self.svg, self.folder.value, self.png_width.value)
                with open(fname, 'rb') as f:
                    data = f.read()
        except (ValueError, OSError) as e:
            self._say(e)
            return
        self.message.value = '{} <a download="{}" href="{}">{}</a>'.format(
            'Your picture is ready:' if self._web
            else 'Saved as <b>{}</b> ·'.format(html.escape(fname)),
            html.escape(os.path.basename(fname)), _data_uri(data, mime),
            '<b>Download {}</b>'.format(kind.upper()) if self._web else 'Download')

    def _uploaded(self, files):
        for f in files:
            self.open_picture(f['name'], bytes(f['content']))
        self._busy = True
        try:
            self.upload.value = ()      # the same file can be opened again
        finally:
            self._busy = False

    def open_picture(self, name, data):
        """Go on from the controls in the bytes of a saved picture"""
        self._change(lambda c, kept: (self._named(gp.controls_from_svg(data, name)), {}),
                     rebuild=True)

    # ---- showing the state
    def _say(self, text, kind='bad'):
        colour = {'bad': '#b3261e', 'good': 'inherit'}[kind]
        text = str(text)
        if "'shape': random_choice needs at least one" in text:
            text = 'Choose at least one shape.'
        self.message.value = '<span style="color:{}">{}</span>'.format(
            colour, html.escape(text))

    def _draw(self):
        """Make the picture; on an error the last one stays"""
        controls = self.controls
        try:
            gp.validate_controls(controls)
            self.svg = gp.make_picture(controls)
        except ValueError as e:
            self._say(e)
            valid = False
        else:
            self._picture.value = _image(self.svg, 'width:100%')
            self.message.value = ''
            valid = True
        self.save_button.disabled = self.png_button.disabled = not valid
        self.undo_button.disabled = not self._history
        self._show_controls()

    def _show_controls(self):
        on = self.show_controls.value
        self.controls_text.layout.display = '' if on else 'none'
        self.controls_text.value = json.dumps(
            self.controls, indent=2, ensure_ascii=False) if on else ''

    def _show_state(self):
        """Set all widgets from the controls"""
        c = self._state[0]
        structure, shapes = _structure(c), _shapes(c)
        kind, canvas = structure['type'], c.get('canvas', {})
        self._busy = True
        try:
            self.kind.value = kind
            self.shuffle.value = structure.get('shuffle', False)
            for name, box in self.shapes.items():
                box.value = name in shapes
                box.disabled = kind == 'lines'
            if not set(shapes) - OPEN_SHAPES:
                self.target.value = 'stroke'        # nothing here has a fill
            name = self.target.value
            entry = c['attributes'].get(name)
            first = entry['input'][0] if entry else None
            self.each.value = gp._is_ref(first) and first['palette'] == 'random'
            self._colours.value = _stripe(colours_of(c, name), 'now') if entry else 'no colour'
            self.keep_palette_button.disabled = not entry
            self.background.value = background_of(c)
            self.author.value = canvas.get('author', gp.DEFAULT_AUTHOR)
            self.copyright.value = canvas.get('copyright', '')
            self.seed.value = c['seed']
            self.keep['Positions'].layout.display = '' if kind == 'random' else 'none'
            self._show_sliders(c)
        finally:
            self._busy = False

    def _show_sliders(self, c):
        self.sliders, self.ranges = {}, {}
        for key, lo, hi, step, value in structure_fields(c):
            whole = STRUCTURE_RANGES[key][2] == 1
            slider = (w.IntSlider if whole else w.FloatSlider)(
                description=LABELS.get(key, key), min=lo, max=hi, step=step, value=value,
                readout_format='d' if whole else _digits(step), style=STYLE, layout={'width': '98%'})
            slider.observe(lambda ch, key=key: self._quiet(lambda v: self._edit(
                with_structure_value, key, _number(v), key=key), ch['new']), 'value')
            self.sliders[key] = slider
        for name, lo, hi, step, value in attribute_fields(c):
            slider = w.FloatRangeSlider(
                description=LABELS.get(name, name), min=lo, max=hi, step=step, value=value,
                readout_format=_digits(step), style=STYLE, layout={'width': '98%'})
            slider.observe(lambda ch, name=name: self._quiet(
                lambda v: self._choose_range(name, v), ch['new']), 'value')
            self.ranges[name] = slider
        self._slider_box.children = list(self.sliders.values())
        self._range_box.children = list(self.ranges.values())


def studio(example='honeycomb', author=None, **options):
    """The control panel, starting with an example file: studio('wave').
    web=True: for a web page, saving gives a download and writes no file"""
    return Studio(example, author, **options)
