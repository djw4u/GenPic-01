# import standard moduls
import copy
import gzip
import json
import os
import random
import re
import zlib
from datetime import datetime
from math import sin, cos, pi, radians, sqrt, isfinite
from random import randint, choice
from xml.sax.saxutils import quoteattr

from lxml import etree

# directory of this module; data files like the color palettes live here
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))

##########################################################
#-------------------------- CONSTANTS -------------------#
##########################################################
# supported figures
FIGURES = ('rect', 'circle', 'polygon', 'line', 'ellipse', 'ngon', 'star', 'arc')

#--------------------------file function------------------------------#
def timestamp():
    """Return a timestamp  of the form YYYYMMDD-HHMM-SSSSSS"""
    return datetime.now().strftime('%Y%m%d-%H%M-%S%f')

def create_output_directory(root = '', form = 'triangle'):
    directory_name = root + form + '-' + timestamp()
    os.mkdir(directory_name)
    return directory_name


def tofile(fname, content):
    """write string based content to file fname """
    with open(fname, 'wt') as f:
        f.write(content)


def fromfile(fname):
    file = open (fname,'rt')
    content = file.read()
    file.close()
    return content

#---------------------------json functions----------------------------#
def save_json(fname, params):
    f = open(fname, 'w')
    json.dump(params, f, sort_keys=True, indent=2)
    f.close()


def load_json(fname):
    f = open(fname, 'r')
    result = json.load(f)
    f.close()
    return result

#---------------------------gzip functions----------------------------#
def gzip_file(fname):
    #gzip eine datei und hänge ein z an das ende
    with open(fname , 'rb') as f_in:
        with gzip.open(fname + 'z', 'wb') as f_out:
            f_out.writelines(f_in)


def unzip_file(fname):
    with open(fname , 'rb') as f:
        content = f.read()
    return gzip.decompress(content)


def gzip_content2file(fname, content):
    with gzip.open(fname, 'wb') as f:
        f.write(content)


def zip_data(string):
    return gzip.compress(bytes(string, 'utf-8'))


def unzip(data):
    return  gzip.decompress(data).decode("utf-8")

#-----------------------coordinate functions------------------------------#
def new_0_coord(pos, new_0 =(40., 55.)):
    """Transform a pos to a cartesian coordinate system with new_0 as zero point"""
    return [new_0[i] + pos[i] for i in [0, 1]]


def polar2cartesian(r, theta):
    """ Transform a polar position r, theta to a cartesian point (x, y)"""
    x = r * cos(theta)
    y = r * sin(theta)
    return (x, y)


def round_coord_2(p):
    """round a 2-dim point p to 2 digits"""
    return ( round(p[0], 2), round(p[1], 2) )

#-----------------------structurial functions------------------------------#
def spiral_points(rotations, length, nr_of_points):
    def spiral_radius_list(length,steps):
        """return al list of the radius for a spiral"""
        dr = float(length) / steps
        return [dr * i for i in range(steps)]

    def spiral_angle_list(rotations, steps):
        """return al list of the  angles for a spiral"""
        return [((rotations*2*pi)/steps) * i for i in range(steps)]

    return list(map(polar2cartesian, spiral_radius_list(length, nr_of_points),
            spiral_angle_list(rotations, nr_of_points)))


def circles(nr_of_cir, min_r, max_r, nr_of_points):
    def circle_points(r, nr_of_points):
        return  list(map(polar2cartesian, nr_of_points * [r],
            [((2* pi) / nr_of_points) * i for i in range(nr_of_points)]))

    dr = (max_r - min_r) / float(nr_of_cir)
    points =[]
    for s in range(nr_of_cir):
        points += circle_points( min_r + s * dr, nr_of_points)
    return points


def honeycomb_cells(rows, columns, area):
    """Boxes (x, y, w, h) of the largest honeycomb that fits the area, centred,
    row by row; every second row is shifted by half a cell. A regular hexagon
    with a corner on top fills its box, neighbours share edges."""
    x0, y0, x1, y1 = area
    wide = columns + (0.5 if rows > 1 else 0)       # in cell widths
    high = 0.75 * (rows - 1) + 1                    # in cell heights
    w = min((x1 - x0) / wide, (y1 - y0) / high * SIN60)
    h = w / SIN60
    left = (x0 + x1 - wide * w) / 2
    top = (y0 + y1 - high * h) / 2
    return [(left + (c + r % 2 / 2) * w, top + 0.75 * r * h, w, h)
            for r in range(rows) for c in range(columns)]


def wave_points(rows, columns, waves, amplitude, area):
    """Points on sine waves across the area, one wave line per row, first up"""
    x0, y0, x1, y1 = area
    return [(x0 + (c + 0.5) / columns * (x1 - x0),
             y0 + (r + 0.5) / rows * (y1 - y0)
             - amplitude * sin(2 * pi * waves * (c + 0.5) / columns))
            for r in range(rows) for c in range(columns)]


def sunflower_points(nr_of_points, max_r):
    """Evenly spread points in a circle, placed like sunflower seeds"""
    golden_angle = pi * (3 - sqrt(5))
    return [polar2cartesian(max_r * sqrt((i + 0.5) / nr_of_points), i * golden_angle)
            for i in range(nr_of_points)]


def get_random_border_point(start_x=0, end_x=100, start_y=0, end_y=100):
    """return a Point which lays on the border of the picture
    Used to create parallel lines"""
    fixed_side = choice(('x', 'y'))
    if fixed_side == 'x':
        fixed_num = choice((start_x, end_x))
        var = randint(start_y, end_y)
        return(fixed_num, var)
    elif fixed_side == 'y':
        fixed_num = choice((start_y, end_y))
        var = randint(start_x, end_x)
        return(var, fixed_num)


# manage colors
def rgb_rand(step=3):
    return random.randrange(0, 255, step)


def rgb2hex(r, g, b):
    return ('#%02x%02x%02x' % (r, g, b)).upper()


def rgb2svg(r, g, b):
    return 'rgb({}, {}, {})'.format(r, g, b)


# algorithms to generate attributes for json controls. Each takes ONE list
# as input, so that the controls are plain json: {"func": ..., "input": [...]}
# rng: a random.Random object; the global random module is only the fallback
def random_choice(values, rng=random):
    return rng.choice(values)


def random_randint(values, rng=random):
    return rng.randint(*values)


def random_randrange(values, rng=random):
    return rng.randrange(*values)


def fifo_loop(seq):
    """Return the first value and move it to the end (endless loop)"""
    result = seq.pop(0)
    seq.append(result)
    return result


# functions of the json controls, callable by their names
#   e.g. {"func": "random_randint", "input": [[10, 25]]}
RM_FUNCTION = {'random_randint': random_randint,
               'random_randrange': random_randrange,
               'random_choice': random_choice,
               'fifo_loop': fifo_loop}


#---------------------------- palettes (spec 004) ----------------------------#
PALETTE_FILE = os.path.join(MODULE_DIR, 'color-palettes.json')

# the 147 colour keywords of SVG 1.1
SVG_COLOR_NAMES = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond
blue blueviolet brown burlywood cadetblue chartreuse chocolate coral
cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid
darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey
darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod
gray grey green greenyellow honeydew hotpink indianred indigo ivory khaki
lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon
lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue
lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue
mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin
navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod
palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum
powderblue purple red rosybrown royalblue saddlebrown salmon sandybrown
seagreen seashell sienna silver skyblue slateblue slategray slategrey snow
springgreen steelblue tan teal thistle tomato turquoise violet wheat white
whitesmoke yellow yellowgreen""".split())

_HEX = frozenset('0123456789abcdefABCDEF')


def is_color(value):
    """#RRGGBB or an SVG colour name"""
    if not isinstance(value, str):
        return False
    if value.startswith('#'):
        return len(value) == 7 and all(c in _HEX for c in value[1:])
    return value in SVG_COLOR_NAMES


def load_palettes(fname=None):
    """All palettes of the palette file as {number: [colours]}"""
    fname = fname or PALETTE_FILE
    palettes = {}
    for key, colors in load_json(fname).items():
        bad = [c for c in colors if not is_color(c)]
        if not colors or bad:
            raise ValueError('{}: palette {} has invalid colours {}'.format(fname, key, bad))
        palettes[int(key)] = colors
    return palettes


def get_palette(number, fname=None):
    palettes = load_palettes(fname)
    if int(number) not in palettes:
        raise ValueError('palette {} does not exist'.format(number))
    return palettes[int(number)]


def random_palette(rng, palettes=None, min_colors=1):
    """(number, colours) of a palette with at least min_colors, picked with rng"""
    palettes = palettes if palettes is not None else load_palettes()
    if not any(len(colors) >= min_colors for colors in palettes.values()):
        raise ValueError('no palette has {} colours'.format(min_colors))
    numbers = sorted(palettes)
    # draw again instead of filtering first: a first pick that fits stays the same
    while True:
        number = rng.choice(numbers)
        if len(palettes[number]) >= min_colors:
            return number, palettes[number]


def generate_palette(count, rng, steps=(1, 1, 1)):
    """count random colours #RRGGBB; channel values from range(0, 255, step)"""
    return [rgb2hex(*(rng.randrange(0, 255, st) for st in steps))
            for _ in range(count)]


def add_palette(colors, fname=None):
    """Add a palette under the next free number, return the number"""
    fname = fname or PALETTE_FILE
    colors = list(colors)
    if not colors or not all(is_color(c) for c in colors):
        raise ValueError('add_palette: not a list of colours: {}'.format(colors))
    # an own palette file is started when it does not exist yet
    new = fname != PALETTE_FILE and not os.path.exists(fname)
    palettes = {} if new else load_json(fname)
    number = max((int(k) for k in palettes), default=0) + 1
    palettes[str(number)] = colors
    text = '{' + ',\n'.join('"{}": {}'.format(k, json.dumps(v))
                            for k, v in palettes.items()) + '}\n'
    # write a new file and swap it in, so a failed write keeps the old palettes
    tmp = fname + '.tmp'
    try:
        tofile(tmp, text)
        os.replace(tmp, fname)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return number


def palette_to_html(palettes):
    """HTML table of colour swatches; palettes: numbers and/or colour lists"""
    td = ('<td style="background-color:{0};width:70px;height:40px;'
          'font-size:9px;text-align:center;color:{1}">{2}</td>')
    rows = []
    for p in palettes:
        label, colors = (str(p), get_palette(p)) if isinstance(p, int) else ('-', p)
        cells = ''.join(td.format(c, 'black' if _light(c) else 'white', _label(c))
                        for c in colors)
        rows.append('<tr><th style="padding-right:8px">{}</th>{}</tr>'.format(label, cells))
    return '<table style="border-collapse:collapse">' + ''.join(rows) + '</table>'


def _label(color):
    """Names get a white label: their brightness is not known here"""
    if color.startswith('#'):
        return color
    return '<span style="background-color:white;color:black">{}</span>'.format(color)


def _light(color):
    if not color.startswith('#'):
        return True
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b > 140



#--------------------- figure geometry (spec 002) ----------------------#
SIN60 = sin(pi / 3)

STROKE_ATTRIBUTES = ('id', 'stroke', 'stroke-opacity', 'stroke-width')
FILL_ATTRIBUTES = STROKE_ATTRIBUTES + ('fill', 'opacity')
LINE_ATTRIBUTES = STROKE_ATTRIBUTES + ('stroke-linecap',)
BOX_ATTRIBUTES = ('x', 'y', 'width', 'height')
LINE_POINTS = ('x1', 'y1', 'x2', 'y2')
# shapes drawn inside a box; an arc is an open line but has a box, too
BOX_SHAPES = ('rect', 'circle', 'polygon', 'ellipse', 'ngon', 'star', 'arc')
# spec 005: values of the new shapes when the controls do not give them
SHAPE_DEFAULTS = {'sides': 6, 'spikes': 5, 'inner': 0.4, 'sweep': 180}


def fmt_num(v):
    """Round a computed number to 2 decimals, no trailing zeros"""
    v = round(float(v), 2)
    return str(int(v)) if v.is_integer() else str(v)


def _shape_value(values, name):
    return values.get(name, SHAPE_DEFAULTS[name])


def _rotation(values):
    angle = values.get('transform', 0)
    if not angle:
        return {}
    x, y, w, h = (values[k] for k in BOX_ATTRIBUTES)
    return {'transform': 'rotate({}, {}, {})'.format(
        angle, fmt_num(x + w / 2), fmt_num(y + h / 2))}


def triangle_in_box(x, y, w, h):
    """Largest equilateral triangle, flat side on top, centred in the box"""
    side = min(w, h / SIN60)
    th = side * SIN60
    x0 = x + (w - side) / 2
    y0 = y + (h - th) / 2
    return ((x0, y0), (x0 + side, y0), (x0 + side / 2, y0 + th))


def corners_in_box(radii, x, y, w, h):
    """Corners at equal angles, first one on top, with the given distances from
    the middle; scaled to the largest size that fits and centred in the box"""
    n = len(radii)
    ps = [polar2cartesian(r, 2 * pi * i / n - pi / 2) for i, r in enumerate(radii)]
    (x0, x1), (y0, y1) = ((min(c), max(c)) for c in zip(*ps))
    scale = min(w / (x1 - x0), h / (y1 - y0))
    return [(x + w / 2 + (px - (x0 + x1) / 2) * scale,
             y + h / 2 + (py - (y0 + y1) / 2) * scale) for px, py in ps]


def arc_path(sweep, x, y, w, h):
    """Arc of sweep degrees on the largest circle in the box, its middle on top.
    Drawn as two halves, so that a full circle works as well."""
    radius = min(w, h) / 2
    ps = []
    for angle in (-90 - sweep / 2, -90, -90 + sweep / 2):
        px, py = polar2cartesian(radius, radians(angle))
        ps.append(fmt_num(x + w / 2 + px) + ' ' + fmt_num(y + h / 2 + py))
    half = ' A {0} {0} 0 0 1 '.format(fmt_num(radius))
    return 'M ' + half.join(ps)


def line_in_box(x, y, w, h, angle=0):
    """End points of a line as long as the box is wide, through the box centre,
    rotated by angle degrees like SVG rotate()"""
    cx, cy = x + w / 2, y + h / 2
    dx, dy = polar2cartesian(w / 2, radians(angle))
    return dict(zip(LINE_POINTS, map(_clean, (cx - dx, cy - dy, cx + dx, cy + dy))))


def build_figure(values, fill_box=False):
    """Turn one figure's chosen values into {'tag': svg tag, 'attrs': {...}}
    following the box model of specs 002 and 005. No randomness.
    fill_box: stretch a triangle to the whole box instead of keeping it equilateral"""
    shape = tag = values['shape']
    if shape == 'line':
        geometry = {k: str(values[k]) for k in LINE_POINTS}
        style_keys = LINE_ATTRIBUTES
    elif shape in BOX_SHAPES:
        x, y, w, h = (values[k] for k in BOX_ATTRIBUTES)
        if shape == 'rect':
            geometry = {k: str(values[k]) for k in BOX_ATTRIBUTES}
            geometry.update(_rotation(values))
        elif shape == 'circle':
            geometry = {'cx': fmt_num(x + w / 2), 'cy': fmt_num(y + h / 2),
                        'r': fmt_num(min(w, h) / 2)}
        elif shape == 'ellipse':
            geometry = {'cx': fmt_num(x + w / 2), 'cy': fmt_num(y + h / 2),
                        'rx': fmt_num(w / 2), 'ry': fmt_num(h / 2)}
            geometry.update(_rotation(values))
        elif shape == 'arc':
            tag = 'path'
            geometry = {'d': arc_path(_shape_value(values, 'sweep'), x, y, w, h),
                        'fill': 'none'}
            geometry.update(_rotation(values))
        else:
            tag = 'polygon'
            if shape == 'polygon':
                corners = (((x, y), (x + w, y), (x + w / 2, y + h)) if fill_box
                           else triangle_in_box(x, y, w, h))
            elif shape == 'ngon':
                corners = corners_in_box([1] * _shape_value(values, 'sides'), x, y, w, h)
            else:
                corners = corners_in_box([1, _shape_value(values, 'inner')]
                                         * _shape_value(values, 'spikes'), x, y, w, h)
            geometry = {'points': ' '.join(fmt_num(px) + ',' + fmt_num(py)
                                           for px, py in corners)}
            geometry.update(_rotation(values))
        style_keys = LINE_ATTRIBUTES if shape == 'arc' else FILL_ATTRIBUTES
    else:
        raise ValueError('unsupported shape: {}'.format(shape))
    attrs = dict(geometry)
    attrs.update({k: str(values[k]) for k in style_keys if k in values})
    return {'tag': tag, 'attrs': attrs}


def figure_to_svg(figure):
    """SVG element string of a figure, attributes sorted by name"""
    attrs = ' '.join('{}={}'.format(k, quoteattr(figure['attrs'][k]))
                     for k in sorted(figure['attrs']))
    return '<{} {}/>'.format(figure['tag'], attrs)


#----------------------- json controls (spec 001) -----------------------#
CONTROLS_FORMAT = 1
CONTROL_FUNCTIONS = ('random_choice', 'random_randint', 'random_randrange',
                     'fifo_loop')
CONTROL_ATTRIBUTES = ('shape', 'id', 'stroke', 'stroke-opacity', 'stroke-width',
                      'x', 'y', 'width', 'height', 'transform',
                      'x1', 'x2', 'y1', 'y2', 'stroke-linecap',
                      'fill', 'opacity') + tuple(SHAPE_DEFAULTS)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _check_input(name, func, inp):
    """Raise ValueError if inp does not fit func. name is the attribute."""
    def fail(msg):
        raise ValueError("attribute '{}': {} {}".format(name, func, msg))

    if not (isinstance(inp, list) and len(inp) == 1 and isinstance(inp[0], list)):
        fail('input must be a list holding one list, e.g. [[1, 2]]')
    args = inp[0]
    if func in ('random_choice', 'fifo_loop'):
        if not args:
            fail('needs at least one value')
    elif func == 'random_randint':
        if len(args) != 2 or not all(_is_int(a) for a in args):
            fail('needs exactly two integers [a, b]')
        if args[0] > args[1]:
            fail('needs a <= b')
    elif func == 'random_randrange':
        if not 1 <= len(args) <= 3 or not all(_is_int(a) for a in args):
            fail('needs one to three integers [start, stop, step]')
        try:
            range(*args)[0]
        except (IndexError, ValueError):
            fail('range is empty')


COLOR_ATTRIBUTES = ('fill', 'stroke')


class _PaletteSource:
    """Loads the palette file only when it is needed, at most once"""
    def __init__(self, fname=None):
        self.fname, self._palettes = fname, None

    def get(self):
        if self._palettes is None:
            self._palettes = load_palettes(self.fname)
        return self._palettes


def _is_ref(v):
    return isinstance(v, dict)


def _ref_source(ref):
    """The part of a reference that decides its colours"""
    return {k: copy.deepcopy(ref[k]) for k in ('palette', 'take', 'index') if k in ref}


def _check_not_edited(where, ref):
    """Resolved colours must belong to the reference as it is now. Pictures
    saved before 'source' existed do not have it and are accepted."""
    if 'colors' in ref and 'source' in ref and ref['source'] != _ref_source(ref):
        raise ValueError("{}: palette reference was changed after its colours were "
                         "chosen; replace the whole reference, e.g. {{'palette': 1}}, "
                         "to get new colours".format(where))


def _colors_needed(ref):
    """How many colours a palette must have for 'take' and 'index'"""
    if 'take' in ref:
        return ref['take'][1]
    return ref.get('index', 0) + 1


def _check_palette_ref(where, ref, source, background=False):
    """Check a palette reference (spec 004); where names it in errors"""
    def fail(msg):
        raise ValueError('{}: palette reference {}'.format(where, msg))

    allowed = {'palette', 'take', 'colors', 'chosen', 'source'} | (
        {'index', 'color'} if background else set())
    unknown = set(ref) - allowed
    if unknown:
        fail('has unknown keys {}'.format(sorted(unknown)))
    if 'colors' in ref:
        cs = ref['colors']
        if not (isinstance(cs, list) and cs and all(is_color(c) for c in cs)):
            fail("'colors' must be a non-empty list of colours")
    if 'color' in ref and not is_color(ref['color']):
        fail("'color' is not a colour")
    p = ref.get('palette')
    size = len(ref['colors']) if 'colors' in ref else None
    full = None
    if _is_int(p):
        if 'colors' not in ref:
            if p not in source.get():
                fail('palette {} does not exist'.format(p))
            full = len(source.get()[p])
    elif p == 'random':
        pass
    elif isinstance(p, dict):
        if set(p) - {'generate', 'steps'} or not (_is_int(p.get('generate'))
                                                  and p['generate'] > 0):
            fail("'generate' must be a positive integer")
        st = p.get('steps', [1, 1, 1])
        if not (isinstance(st, list) and len(st) == 3
                and all(_is_int(v) and 1 <= v <= 255 for v in st)):
            fail("'steps' must be three integers 1 ... 255")
        full = p['generate']
    else:
        fail("'palette' must be a number, \"random\" or {\"generate\": n}")
    if 'take' in ref:
        t = ref['take']
        if not (isinstance(t, list) and len(t) == 2 and all(_is_int(v) for v in t)
                and 0 <= t[0] < t[1]):
            fail("'take' must be [start, stop] with 0 <= start < stop")
        if 'colors' not in ref and full is not None and t[1] > full:
            fail("'take' {} is outside the palette of {} colours".format(t, full))
        if size is None:
            size = t[1] - t[0]
    elif size is None:
        size = full
    if 'index' in ref:
        i = ref['index']
        if not (_is_int(i) and i >= 0) or (size is not None and i >= size):
            fail("'index' {} is outside the palette".format(i))
    if p == 'random' and 'colors' not in ref:
        need = _colors_needed(ref)
        if all(len(colors) < need for colors in source.get().values()):
            fail('needs {} colours, no palette has that many'.format(need))
    _check_not_edited(where, ref)


def validate_controls(controls, palette_file=None):
    """Check controls against specs 001-004, raise ValueError naming the problem"""
    source = _PaletteSource(palette_file)
    if not isinstance(controls, dict):
        raise ValueError('controls must be a json object')
    if controls.get('format') != CONTROLS_FORMAT:
        raise ValueError("format: must be {}".format(CONTROLS_FORMAT))
    if 'seed' in controls and not _is_int(controls['seed']):
        raise ValueError('seed: must be an integer')
    attributes = controls.get('attributes')
    if not isinstance(attributes, dict):
        raise ValueError('attributes: missing or not an object')
    if 'shape' not in attributes:
        raise ValueError("attributes: 'shape' is required")
    for name, entry in attributes.items():
        if name not in CONTROL_ATTRIBUTES:
            raise ValueError("attribute '{}': unknown attribute".format(name))
        if not isinstance(entry, dict) or set(entry) != {'func', 'input'}:
            raise ValueError("attribute '{}': needs exactly the keys "
                             "'func' and 'input'".format(name))
        func = entry['func']
        if func not in CONTROL_FUNCTIONS:
            raise ValueError("attribute '{}': unknown func '{}'".format(name, func))
        inp = entry['input']
        if isinstance(inp, list) and len(inp) == 1 and _is_ref(inp[0]):
            where = "attribute '{}'".format(name)
            if name not in COLOR_ATTRIBUTES:
                raise ValueError(where + ': palette references only for fill and stroke')
            if func not in ('random_choice', 'fifo_loop'):
                raise ValueError(where + ': palette references need random_choice or fifo_loop')
            _check_palette_ref(where, inp[0], source)
        else:
            _check_input(name, func, inp)
            if name in COLOR_ATTRIBUTES:
                bad = [v for v in _possible_values(entry) if not is_color(v)]
                if bad:
                    raise ValueError("attribute '{}': {} are not colours".format(name, bad))
    shape = attributes['shape']
    if shape['func'] not in ('random_choice', 'fifo_loop'):
        raise ValueError("attribute 'shape': func must be random_choice or fifo_loop")
    wrong = [v for v in shape['input'][0] if v not in FIGURES]
    if wrong:
        raise ValueError("attribute 'shape': unsupported shapes {}".format(wrong))
    _check_canvas(controls.get('canvas', {}), source)
    provided = _check_structure(controls.get('structure', DEFAULT_STRUCTURE),
                                set(shape['input'][0]))
    _check_figure_values(attributes, provided)


NUMBER_ATTRIBUTES = ('x', 'y', 'x1', 'y1', 'x2', 'y2', 'width', 'height',
                     'transform', 'opacity', 'stroke-opacity', 'stroke-width')


def _possible_values(entry):
    """Values an entry can produce: listed values or the range ends"""
    func, args = entry['func'], entry['input'][0]
    if func in ('random_choice', 'fifo_loop'):
        return args
    if func == 'random_randint':
        return args
    r = range(*args)                # random_randrange
    return [r[0], r[-1]]


LINECAPS = ('butt', 'round', 'square')
# characters XML 1.0 does not allow
_NOT_XML = re.compile('[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]')
# a positive SVG length: number and optional unit
_LENGTH = re.compile(r'([0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:px|in|cm|mm|pt|pc|em|ex|%)?')


def _is_xml_text(v):
    return isinstance(v, str) and not _NOT_XML.search(v)


def _is_length(v):
    m = _LENGTH.fullmatch(v) if isinstance(v, str) else None
    return bool(m) and float(m.group(1)) > 0


def _check_figure_values(attributes, provided=()):
    """Spec 002 checks: needed geometry present, numbers in range.
    provided: attributes set by the structure (spec 003)"""
    shapes = set(attributes['shape']['input'][0])
    needed = []
    if shapes & set(BOX_SHAPES):
        needed += BOX_ATTRIBUTES
    if 'line' in shapes:
        # structures that place boxes turn the box into a line (spec 005)
        needed += ('width',) if 'x' in provided else LINE_POINTS
    for name in needed:
        if name not in attributes and name not in provided:
            raise ValueError("attribute '{}': required for shapes {}".format(
                name, sorted(shapes)))
    for name in NUMBER_ATTRIBUTES:
        if name not in attributes:
            continue
        for v in _possible_values(attributes[name]):
            if not _is_num(v):
                raise ValueError("attribute '{}': {!r} is not a finite number".format(name, v))
            if name in ('width', 'height') and v <= 0:
                raise ValueError("attribute '{}': {!r} is not positive".format(name, v))
            if name in ('opacity', 'stroke-opacity') and not 0 <= v <= 1:
                raise ValueError("attribute '{}': {!r} is outside 0 ... 1".format(name, v))
            if name == 'stroke-width' and v < 0:
                raise ValueError("attribute '{}': {!r} is negative".format(name, v))
    for name, ok, what in (('id', lambda v: v and _is_xml_text(v), 'a text usable as id'),
                           ('stroke-linecap', lambda v: v in LINECAPS,
                            'one of {}'.format(', '.join(LINECAPS))),
                           ('sides', lambda v: _is_int(v) and v >= 3, 'an integer >= 3'),
                           ('spikes', lambda v: _is_int(v) and v >= 3, 'an integer >= 3'),
                           ('inner', lambda v: _is_num(v) and 0 < v <= 1,
                            'a number above 0, at most 1'),
                           ('sweep', lambda v: _is_num(v) and 0 < v <= 360,
                            'an angle above 0, at most 360')):
        if name in attributes:
            for v in _possible_values(attributes[name]):
                if not ok(v):
                    raise ValueError("attribute '{}': {!r} is not {}".format(name, v, what))


def load_controls(fname, palette_file=None):
    """Load and validate a controls file; choose a seed if there is none;
    resolve palette references (spec 004)"""
    controls = load_json(fname)
    validate_controls(controls, palette_file)
    if 'seed' not in controls:
        controls['seed'] = random.SystemRandom().randrange(2**32)
    return resolve_palettes(controls, palette_file)


def _resolve_ref(where, ref, rng, source):
    p = ref['palette']
    if _is_int(p):
        if p not in source.get():
            raise ValueError('{}: palette {} does not exist'.format(where, p))
        colors = source.get()[p]
    elif p == 'random':
        try:
            ref['chosen'], colors = random_palette(rng, source.get(), _colors_needed(ref))
        except ValueError as e:
            raise ValueError('{}: {}'.format(where, e)) from None
    else:
        colors = generate_palette(p['generate'], rng, p.get('steps', (1, 1, 1)))
    if 'take' in ref:
        start, stop = ref['take']
        if stop > len(colors):
            raise ValueError("{}: 'take' {} is outside palette of {} "
                             "colours".format(where, ref['take'], len(colors)))
        colors = colors[start:stop]
    ref['colors'] = list(colors)
    ref['source'] = _ref_source(ref)


def resolve_palettes(controls, palette_file=None):
    """Copy of controls with every palette reference resolved to 'colors'
    (and 'color' for the background). Resolved references stay as they are."""
    controls = copy.deepcopy(controls)
    source = _PaletteSource(palette_file)

    def rng_for(where):
        if 'seed' not in controls:
            raise ValueError('seed: needed to resolve palette references')
        return random.Random('{}:palette:{}'.format(controls['seed'], where))

    for name in sorted(controls['attributes']):
        inp = controls['attributes'][name]['input']
        if len(inp) == 1 and _is_ref(inp[0]):
            where = "attribute '{}'".format(name)
            _check_not_edited(where, inp[0])
            if 'colors' not in inp[0]:
                _resolve_ref(where, inp[0], rng_for(name), source)
    bg_fill = controls.get('canvas', {}).get('background', {}).get('fill')
    if _is_ref(bg_fill):
        _check_not_edited('canvas.background.fill', bg_fill)
    if _is_ref(bg_fill) and ('colors' not in bg_fill or 'color' not in bg_fill):
        rng = rng_for('canvas.background.fill')
        if 'colors' not in bg_fill:
            _resolve_ref('canvas.background.fill', bg_fill, rng, source)
        colors = bg_fill['colors']
        if 'index' in bg_fill:
            if bg_fill['index'] >= len(colors):
                raise ValueError("canvas.background.fill: 'index' is outside the palette")
            bg_fill['color'] = colors[bg_fill['index']]
        else:
            bg_fill['color'] = rng.choice(colors)
    return controls


def _entry_args(name, entry):
    inp = entry['input']
    if len(inp) == 1 and _is_ref(inp[0]):
        if 'colors' not in inp[0]:
            raise ValueError("attribute '{}': unresolved palette reference, "
                             "use resolve_palettes".format(name))
        return [inp[0]['colors']]
    return inp


def _attribute_value(name, entry, rng, fifo_state):
    args = _entry_args(name, entry)
    if entry['func'] == 'fifo_loop':
        values = args[0]
        pos = fifo_state.get(name, 0)
        fifo_state[name] = pos + 1
        return values[pos % len(values)]
    return RM_FUNCTION[entry['func']](*args, rng=rng)


def generate_figure(controls, rng, fifo_state=None):
    """Choose one figure's values from validated controls and build it.
    rng: random.Random; fifo_state: dict of fifo_loop positions (kept by
    the caller across figures, the controls are never changed)"""
    if fifo_state is None:
        fifo_state = {}
    return build_figure(_choose_values(controls, rng, fifo_state))


def _choose_values(controls, rng, fifo_state, skip=()):
    """One figure's values; attributes in skip are set by the structure"""
    attributes = controls['attributes']
    return {k: _attribute_value(k, attributes[k], rng, fifo_state)
            for k in sorted(attributes) if k not in skip}


def _figure_rng(controls):
    """The generator all figures of a picture are drawn from"""
    if 'seed' not in controls:
        raise ValueError('seed: needed to generate figures')
    return random.Random(controls['seed'])


def generate_figures(controls, count, palette_file=None):
    """Return count figure values, reproducible from controls['seed']"""
    controls = resolve_palettes(controls, palette_file)
    rng = _figure_rng(controls)
    fifo_state = {}
    return [generate_figure(controls, rng, fifo_state) for _ in range(count)]


#------------------------ pictures (spec 003) ---------------------------#
SVG_NS = 'http://www.w3.org/2000/svg'
CONTROLS_DESC_ID = 'genpic-controls'

# named in every picture whose controls have no canvas.author
DEFAULT_AUTHOR = 'J. Wendt'
CANVAS_DEFAULTS = {'width': 100, 'height': 100, 'size': ['21in', '21in'],
                   'background': {'fill': 'white', 'opacity': 1,
                                  'stroke': 'goldenrod', 'stroke-opacity': 0.7,
                                  'stroke-width': 0.5}}
BACKGROUND_TEXT = ('fill', 'stroke')
BACKGROUND_NUMBERS = ('opacity', 'stroke-opacity', 'stroke-width')

DEFAULT_STRUCTURE = {'type': 'random', 'count': 50}
# per structure type: required keys, optional keys
STRUCTURE_KEYS = {
    'random':  ((), ('count',)),
    'grid':    (('rows', 'columns'), ('area',)),
    'spiral':  (('count', 'rotations', 'length'), ('centre',)),
    'circles': (('rings', 'points_per_ring', 'min_r', 'max_r'), ('centre',)),
    'lines':   (('count', 'origins'), ('origin_area', 'target_area')),
    'honeycomb': (('rows', 'columns'), ('area',)),
    'wave':    (('columns', 'waves', 'amplitude'), ('rows', 'area')),
    'sunflower': (('count', 'max_r'), ('centre',)),
}
COUNT_KEYS = ('count', 'rows', 'columns', 'rings', 'points_per_ring', 'origins')
AREA_KEYS = ('area', 'origin_area', 'target_area')
# figure attributes each structure sets ('x', 'y' via the box centre)
STRUCTURE_SETS = {'random': (), 'grid': BOX_ATTRIBUTES, 'spiral': ('x', 'y'),
                  'circles': ('x', 'y'), 'lines': LINE_POINTS,
                  'honeycomb': BOX_ATTRIBUTES, 'wave': ('x', 'y'),
                  'sunflower': ('x', 'y')}


def _is_num(v):
    """int or finite float; json.load also accepts NaN and Infinity"""
    return _is_int(v) or (isinstance(v, float) and isfinite(v))


def _check_canvas(canvas, source=None):
    if not isinstance(canvas, dict):
        raise ValueError('canvas: must be an object')
    for key, v in canvas.items():
        if key in ('width', 'height'):
            if not _is_num(v) or v <= 0:
                raise ValueError('canvas.{}: must be a positive number'.format(key))
        elif key == 'size':
            if not (isinstance(v, list) and len(v) == 2
                    and all(_is_length(e) for e in v)):
                raise ValueError('canvas.size: must be two lengths, e.g. ["21in", "21in"]')
        elif key == 'copyright':
            if not _is_xml_text(v):
                raise ValueError('canvas.copyright: must be a string without '
                                 'control characters')
        elif key == 'author':
            if not (_is_xml_text(v) and v.strip()):
                raise ValueError('canvas.author: must be a name without '
                                 'control characters')
        elif key == 'background':
            if not isinstance(v, dict):
                raise ValueError('canvas.background: must be an object')
            for bkey, bv in v.items():
                if bkey == 'fill' and _is_ref(bv):
                    _check_palette_ref('canvas.background.fill', bv,
                                       source or _PaletteSource(), background=True)
                    ok = True
                elif bkey in BACKGROUND_TEXT:
                    ok = is_color(bv)
                elif bkey in BACKGROUND_NUMBERS:
                    ok = _is_num(bv)
                    if ok and (bv < 0 or bkey != 'stroke-width' and bv > 1):
                        raise ValueError('canvas.background.{}: {} is out of range'
                                         .format(bkey, bv))
                else:
                    raise ValueError('canvas.background.{}: unknown key'.format(bkey))
                if not ok:
                    raise ValueError('canvas.background.{}: wrong type'.format(bkey))
        else:
            raise ValueError('canvas.{}: unknown key'.format(key))


def _check_structure(structure, shapes):
    """Check the structure, return the figure attributes it sets"""
    if not isinstance(structure, dict):
        raise ValueError('structure: must be an object')
    kind = structure.get('type')
    if not isinstance(kind, str) or kind not in STRUCTURE_KEYS:
        raise ValueError('structure.type: must be one of {}'.format(sorted(STRUCTURE_KEYS)))
    required, optional = STRUCTURE_KEYS[kind]
    for key in structure:
        if key not in required + optional + ('type', 'shuffle'):
            raise ValueError('structure.{}: unknown key for type {}'.format(key, kind))
    for key in required:
        if key not in structure:
            raise ValueError('structure.{}: required for type {}'.format(key, kind))
    for key, v in structure.items():
        if key in COUNT_KEYS and not (_is_int(v) and v > 0):
            raise ValueError('structure.{}: must be a positive integer'.format(key))
        if key in AREA_KEYS and not (isinstance(v, list) and len(v) == 4
                                     and all(_is_num(e) for e in v)
                                     and v[0] < v[2] and v[1] < v[3]):
            raise ValueError('structure.{}: must be [x_min, y_min, x_max, y_max]'
                             ' with min < max'.format(key))
        if key == 'centre' and not (isinstance(v, list) and len(v) == 2
                                    and all(_is_num(e) for e in v)):
            raise ValueError('structure.centre: must be [x, y]')
        if key in ('rotations', 'length', 'waves', 'amplitude') and not (_is_num(v) and v > 0):
            raise ValueError('structure.{}: must be a positive number'.format(key))
        if key in ('min_r', 'max_r') and not (_is_num(v) and v >= 0):
            raise ValueError('structure.{}: must be a number >= 0'.format(key))
        if key == 'shuffle' and not isinstance(v, bool):
            raise ValueError('structure.shuffle: must be true or false')
    if kind == 'circles' and structure['min_r'] > structure['max_r']:
        raise ValueError('structure.min_r: must not be larger than max_r')
    if kind == 'sunflower' and structure['max_r'] == 0:
        raise ValueError('structure.max_r: must be a positive number')
    if kind == 'lines' and shapes != {'line'}:
        raise ValueError("structure lines: shape must produce only 'line'")
    return STRUCTURE_SETS[kind]


def _clean(v):
    """Round a computed coordinate to 2 decimals, int when whole"""
    v = round(float(v), 2)
    return int(v) if v.is_integer() else v


def _canvas(controls):
    canvas = dict(CANVAS_DEFAULTS)
    canvas.update(controls.get('canvas', {}))
    canvas['background'] = dict(CANVAS_DEFAULTS['background'],
                                **controls.get('canvas', {}).get('background', {}))
    if _is_ref(canvas['background']['fill']):
        canvas['background']['fill'] = canvas['background']['fill']['color']
    return canvas


def _random_point(area, rng):
    return (_clean(rng.uniform(area[0], area[2])),
            _clean(rng.uniform(area[1], area[3])))


def _placements(structure, canvas, rng):
    """One dict per figure with the values the structure sets"""
    kind = structure['type']
    whole = [0, 0, canvas['width'], canvas['height']]
    centre = structure.get('centre', [canvas['width'] / 2, canvas['height'] / 2])
    if kind == 'random':
        return [{} for _ in range(structure.get('count', DEFAULT_STRUCTURE['count']))]
    if kind in ('grid', 'honeycomb'):
        area = x0, y0, x1, y1 = structure.get('area', whole)
        rows, cols = structure['rows'], structure['columns']
        if kind == 'grid':
            w, h = (x1 - x0) / cols, (y1 - y0) / rows
            cells = [(x0 + c * w, y0 + r * h, w, h)
                     for r in range(rows) for c in range(cols)]
        else:
            cells = honeycomb_cells(rows, cols, area)
        if not (_clean(cells[0][2]) and _clean(cells[0][3])):
            raise ValueError('structure {}: cells are too small, coordinates have '
                             '2 decimals; use a larger canvas or fewer cells'.format(kind))
        return [dict(zip(BOX_ATTRIBUTES, map(_clean, cell))) for cell in cells]
    if kind == 'wave':
        return [{'centre': p} for p in wave_points(
            structure.get('rows', 1), structure['columns'], structure['waves'],
            structure['amplitude'], structure.get('area', whole))]
    if kind == 'spiral':
        points = spiral_points(structure['rotations'], structure['length'],
                               structure['count'])
    elif kind == 'circles':
        points = circles(structure['rings'], structure['min_r'],
                         structure['max_r'], structure['points_per_ring'])
    elif kind == 'sunflower':
        points = sunflower_points(structure['count'], structure['max_r'])
    else:   # lines
        origins = [_random_point(structure.get('origin_area', whole), rng)
                   for _ in range(structure['origins'])]
        target_area = structure.get('target_area', whole)
        result = []
        for _ in range(structure['count']):
            (x1, y1), (x2, y2) = rng.choice(origins), _random_point(target_area, rng)
            result.append({'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
        return result
    return [{'centre': (centre[0] + px, centre[1] + py)} for px, py in points]


def _chosen_figures(controls, rng):
    """(chosen values, placement) of each figure, before any shuffling"""
    structure = controls.get('structure', DEFAULT_STRUCTURE)
    skip = STRUCTURE_SETS[structure['type']]
    fifo_state = {}
    placements = _placements(structure, _canvas(controls), rng)
    return [(_choose_values(controls, rng, fifo_state, skip), place)
            for place in placements]


def fixed_values(controls, names, palette_file=None):
    """{name: entry} that gives every figure the value it has now, whatever
    the seed. Names the picture does not choose are left out (spec 006)."""
    controls = resolve_palettes(controls, palette_file)
    chosen = [values for values, _ in _chosen_figures(controls, _figure_rng(controls))]
    return {name: {'func': 'fifo_loop', 'input': [[values[name] for values in chosen]]}
            for name in names if name in chosen[0]}


def generate_picture(controls, palette_file=None):
    """All figure values of the picture in drawing order (spec 003)"""
    controls = resolve_palettes(controls, palette_file)
    rng = _figure_rng(controls)
    structure = controls.get('structure', DEFAULT_STRUCTURE)
    figures = []
    for values, place in _chosen_figures(controls, rng):
        place = dict(place)
        if 'centre' in place:
            cx, cy = place.pop('centre')
            # a line needs no height
            place['x'] = _clean(cx - values['width'] / 2)
            place['y'] = _clean(cy - values.setdefault('height', 0) / 2)
        values.update(place)
        if values['shape'] == 'line' and 'x' in place:
            values.update(line_in_box(*(values[k] for k in BOX_ATTRIBUTES),
                                      values.get('transform', 0)))
        figures.append(build_figure(values, fill_box=structure['type'] == 'grid'))
    if structure.get('shuffle'):
        rng.shuffle(figures)
    if 'id' not in controls['attributes']:
        for i, f in enumerate(figures, 1):
            f['attrs']['id'] = 'f{}'.format(i)
    return figures


def _svg(tag):
    return '{%s}%s' % (SVG_NS, tag)


def picture_to_svg(controls, figures, created=None, palette_file=None):
    """The SVG document as string; created: timestamp for the copyright"""
    controls = resolve_palettes(controls, palette_file)
    canvas = _canvas(controls)
    w, h = canvas['width'], canvas['height']
    root = etree.Element(_svg('svg'), nsmap={None: SVG_NS}, attrib={
        'width': canvas['size'][0], 'height': canvas['size'][1],
        'viewBox': '0 0 {} {}'.format(w, h), 'version': '1.1'})
    etree.SubElement(root, _svg('desc')).text = (
        'Picture by ' + canvas.get('author', DEFAULT_AUTHOR))
    desc = etree.SubElement(root, _svg('desc'), id=CONTROLS_DESC_ID)
    desc.text = json.dumps(controls, sort_keys=True, ensure_ascii=False,
                           separators=(',', ':'))
    bg = {'id': 'bg', 'x': '0', 'y': '0', 'width': str(w), 'height': str(h)}
    bg.update({k: str(v) for k, v in sorted(canvas['background'].items())})
    etree.SubElement(root, _svg('rect'), attrib=bg)
    for f in figures:
        etree.SubElement(root, _svg(f['tag']),
                         attrib={k: f['attrs'][k] for k in sorted(f['attrs'])})
    if canvas.get('copyright'):
        text = etree.SubElement(root, _svg('text'), attrib={
            'x': '1', 'y': fmt_num(h - 1), 'fill': 'silver',
            'style': 'font-size:0.5mm'})
        text.text = '{} - {}'.format(canvas['copyright'], created or timestamp())
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8',
                          pretty_print=True).decode('utf-8')


def make_picture(controls, created=None, palette_file=None):
    controls = resolve_palettes(controls, palette_file)
    return picture_to_svg(controls, generate_picture(controls), created)


def save_picture(svg, directory='svg', compressed=False):
    """Write pic-<timestamp>.svg or .svgz, return the file name"""
    os.makedirs(directory, exist_ok=True)
    fname = os.path.join(directory, 'pic-' + timestamp()
                         + ('.svgz' if compressed else '.svg'))
    data = svg.encode('utf-8')
    with open(fname, 'wb') as f:
        f.write(gzip.compress(data) if compressed else data)
    return fname


def load_picture_controls(fname, palette_file=None):
    """Read the controls stored in a picture made by make_picture"""
    with open(fname, 'rb') as f:
        return controls_from_svg(f.read(), fname, palette_file)


def controls_from_svg(data, source='picture', palette_file=None):
    """Controls stored in the bytes of an .svg or .svgz; source: for messages"""
    try:
        if data[:2] == b'\x1f\x8b':
            data = gzip.decompress(data)
        root = etree.fromstring(data)
    except (etree.XMLSyntaxError, OSError, EOFError, zlib.error) as e:
        raise ValueError('{}: not an SVG file ({})'.format(source, e)) from None
    desc = root.find('{%s}desc[@id="%s"]' % (SVG_NS, CONTROLS_DESC_ID))
    if desc is None:
        raise ValueError('{}: no GenPic controls found'.format(source))
    try:
        controls = json.loads(desc.text or '')
        validate_controls(controls, palette_file)
    except ValueError as e:
        raise ValueError('{}: {}'.format(source, e)) from None
    return resolve_palettes(controls, palette_file)
