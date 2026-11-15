# import standard moduls
import gzip
import json
import os
import random
from datetime import datetime
from itertools import product
from math import sin, cos, pi
from random import randint, choice

import jinja2
import numpy as np
from lxml import etree

# directory of this module; data files like the color palettes live here
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))

##########################################################
#-------------------------- CONSTANTS -------------------#
##########################################################
# supported figures
FIGURES = ('rect', 'circle', 'polygon', 'line')

#  attributes about the picture
#!!! PICTURE_ATTRIBS = ('nr_of_figures', 'pic_struct', 'figure')
#!!! KEINE GRID RANDOM CIRCLE UND SPIRAL STRUKTUREN IMPLEMNTIERT

# special attributes for different figures which position the SVG elements 
LINE_ATTRIBS =  ('x1', 'x2', 'y1', 'y2')
FIGURE_ATTRIBS = ('x', 'y', 'height', 'width')

# supported SVG 'style' attributes for figures
SVG_ATTRIBS = ('fill', 'opacity', 'stroke',
               'stroke-opacity', 'stroke-width', 'stroke-linecap')

# define the SVG pictures size, background the basic SVG jinja2 template   
PIC_ATTRIBS = {'svg_width':'21in', 'svg_height':'21in',
        'w_points':'100', 'h_points':'100',
        'fill':'white', 'opacity':'1.',
        'stroke':'goldenrod',
        'stroke_opacity':'.7', 'stroke_width':'.5'}

# The basic jinja2 template to generate the SVG picture
jinja2_template ="""<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink/" 
    width="{{svg_width}}" height="{{svg_height}}"
viewBox="0 0 {{w_points}} {{h_points}}" version="1.2">

  <desc>Picture by J. Wendt</desc>
  <!-- START Generator PARAMETERS in Json -->
  <desc>{{gen_params}}</desc>
  <!-- END Generator PARAMETERS in Json -->

  <!-- Show outline of canvas using 'rect' element -->
  <rect id="bg-00" x="0" y="0" width="{{w_points}}" height="{{h_points}}" fill="{{fill}}"
    opacity="{{opacity}}"
  stroke="{{stroke}}" stroke-opacity="{{stroke_opacity}}" stroke-width="{{stroke_width}}"/>

</svg>
"""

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

#---------------------------Geometric functions---------------------------#
def create_triangle(x1,y1, l):
    """Create an isosceles triangle"""
    x2 = x1 + l
    y2 = y1
    x3 = x1 + l/2.
    y3 = y1 + l * sin(pi/3)
    sx = x1 + l/2.
    sy = y1 + l * sin(pi/3) / 2.
    return (x1, y1, x2, y2, x3, y3, sx, sy)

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

#---------------------------------------------------------------------------#
def create_grid(y_steps, x_steps, y_start=0.0, y_end=100.0, x_start=0.0, x_end=100.0):
    """Create a grid to tile a picture with rectangles
    Input:
    x_steps: Number of tiles in the row
    y_steps: Number of tiles in the columns
    ?_start, ?_end: Optinal start and end points for tiling
    Output:
    l: the tiling grid wit upper left tiling start points
    width, height: the width and height of one tile """

    x = np.linspace(x_start, x_end, x_steps +1)
    y = np.linspace(y_start, y_end, y_steps + 1)
    l = [(round(e[0], 3), round(e[1], 3)) for e in  product(x[:-1], y[:-1])]
    width = (x_end - x_start) / x_steps
    height = (y_end - y_start) / y_steps
    return l, width, height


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


#-------------------------- FUNCTIONS -------------------#
# functions to create attributte values are callable by dict keys 
def fifo_func(values):
    return values.pop(0)


def svg_rotate(x, y, w, h,  values=('rc', ((0,90), ))):
        r = RM_FUNCTION[values[0]](*values[1])
        xc = x + 0.5 * w
        yc = y + 0.5 * h
        return 'rotate(' + ', '.join((str(r), str(xc), str(yc))) + ')'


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


def random_sample(values, rng=random):
    return rng.sample(*values)


def fifo_loop(seq):
    """Return the first value and move it to the end (endless loop)"""
    result = seq.pop(0)
    seq.append(result)
    return result


# functions are callable by dict keys
# short keys: tuple params of SVGPicture / Figure, e.g. ('ri', [10, 25])
# long keys:  json controls of generate_figure,
#             e.g. {"func": "random_randint", "input": [[10, 25]]}
RM_FUNCTION = {'ri': random.randint,
               'rr': random.randrange,
               'rc': random.choice,
#              'ro': svg_rotate,
               'ar': fifo_func,
               'random_randint': random_randint,
               'random_randrange': random_randrange,
               'random_choice': random_choice,
               'random_sample': random_sample,
               'fifo_loop': fifo_loop}


def get_palette(palette_id):
    palettes = load_json(os.path.join(MODULE_DIR, 'color-palettes.json'))
    return palettes[str(palette_id)]



#--------------- figures from json controls (string based) ---------------#
def get_grid(rows, cols, start_r=0, stop_r=100, start_c=0, stop_c=100):
    height = (stop_r - start_r) / rows
    width  = (stop_c - start_c) / cols
    grid = list(zip(*[[round(height * i, 2), round(width * j, 2)]
                for i in range(rows) for j in range(cols)]))
    return (grid[0], grid[1], round(height), round(width))


def transform_rotate(x, y, w, h, angle=0):
    xc = x + 0.5 * w
    yc = y + 0.5 * h
    return 'rotate(' + ', '.join((str(angle), str(xc), str(yc))) + ')'


#--------------------- figure geometry (spec 002) ----------------------#
SIN60 = sin(pi / 3)

STROKE_ATTRIBUTES = ('id', 'stroke', 'stroke-opacity', 'stroke-width')
FILL_ATTRIBUTES = STROKE_ATTRIBUTES + ('fill', 'opacity')
LINE_ATTRIBUTES = STROKE_ATTRIBUTES + ('stroke-linecap',)
BOX_ATTRIBUTES = ('x', 'y', 'width', 'height')
LINE_POINTS = ('x1', 'y1', 'x2', 'y2')


def fmt_num(v):
    """Round a computed number to 2 decimals, no trailing zeros"""
    v = round(float(v), 2)
    return str(int(v)) if v.is_integer() else str(v)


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


def build_figure(values):
    """Turn one figure's chosen values into {'tag': shape, 'attrs': {...}}
    following the box model of spec 002. No randomness."""
    shape = values['shape']
    if shape == 'line':
        geometry = {k: str(values[k]) for k in LINE_POINTS}
        style_keys = LINE_ATTRIBUTES
    elif shape in ('rect', 'circle', 'polygon'):
        x, y, w, h = (values[k] for k in BOX_ATTRIBUTES)
        if shape == 'rect':
            geometry = {k: str(values[k]) for k in BOX_ATTRIBUTES}
            geometry.update(_rotation(values))
        elif shape == 'circle':
            geometry = {'cx': fmt_num(x + w / 2), 'cy': fmt_num(y + h / 2),
                        'r': fmt_num(min(w, h) / 2)}
        else:
            geometry = {'points': ' '.join(fmt_num(px) + ',' + fmt_num(py)
                                           for px, py in triangle_in_box(x, y, w, h))}
            geometry.update(_rotation(values))
        style_keys = FILL_ATTRIBUTES
    else:
        raise ValueError('unsupported shape: {}'.format(shape))
    attrs = dict(geometry)
    attrs.update({k: str(values[k]) for k in style_keys if k in values})
    return {'tag': shape, 'attrs': attrs}


def figure_to_svg(figure):
    """SVG element string of a figure, attributes sorted by name"""
    attrs = ' '.join('{}="{}"'.format(k, figure['attrs'][k])
                     for k in sorted(figure['attrs']))
    return '<{} {}/>'.format(figure['tag'], attrs)


#----------------------- json controls (spec 001) -----------------------#
CONTROLS_FORMAT = 1
CONTROL_FUNCTIONS = ('random_choice', 'random_randint', 'random_randrange',
                     'random_sample', 'fifo_loop')
CONTROL_ATTRIBUTES = ('shape', 'id', 'stroke', 'stroke-opacity', 'stroke-width',
                      'x', 'y', 'width', 'height', 'transform',
                      'x1', 'x2', 'y1', 'y2', 'stroke-linecap',
                      'fill', 'opacity')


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
    elif func == 'random_sample':
        if (len(args) != 2 or not isinstance(args[0], list)
                or not _is_int(args[1]) or not 0 <= args[1] <= len(args[0])):
            fail('needs [[population], k] with 0 <= k <= len(population)')


def validate_controls(controls):
    """Check controls against spec 001, raise ValueError naming the problem"""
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
        _check_input(name, func, entry['input'])
    shape = attributes['shape']
    if shape['func'] not in ('random_choice', 'fifo_loop'):
        raise ValueError("attribute 'shape': func must be random_choice or fifo_loop")
    wrong = [v for v in shape['input'][0] if v not in FIGURES]
    if wrong:
        raise ValueError("attribute 'shape': unsupported shapes {}".format(wrong))
    _check_figure_values(attributes)


NUMBER_ATTRIBUTES = ('x', 'y', 'x1', 'y1', 'x2', 'y2', 'width', 'height',
                     'transform', 'opacity', 'stroke-opacity', 'stroke-width')


def _possible_values(entry):
    """Values an entry can produce: listed values or the range ends"""
    func, args = entry['func'], entry['input'][0]
    if func in ('random_choice', 'fifo_loop'):
        return args
    if func == 'random_randint':
        return args
    if func == 'random_randrange':
        r = range(*args)
        return [r[0], r[-1]]
    return [list(args[0])]          # random_sample produces a list


def _check_figure_values(attributes):
    """Spec 002 checks: needed geometry present, numbers in range"""
    shapes = set(attributes['shape']['input'][0])
    needed = []
    if shapes & {'rect', 'circle', 'polygon'}:
        needed += BOX_ATTRIBUTES
    if 'line' in shapes:
        needed += LINE_POINTS
    for name in needed:
        if name not in attributes:
            raise ValueError("attribute '{}': required for shapes {}".format(
                name, sorted(shapes)))
    for name in NUMBER_ATTRIBUTES:
        if name not in attributes:
            continue
        for v in _possible_values(attributes[name]):
            if not (_is_int(v) or isinstance(v, float)):
                raise ValueError("attribute '{}': {!r} is not a number".format(name, v))
            if name in ('width', 'height') and v <= 0:
                raise ValueError("attribute '{}': {!r} is not positive".format(name, v))
            if name in ('opacity', 'stroke-opacity') and not 0 <= v <= 1:
                raise ValueError("attribute '{}': {!r} is outside 0 ... 1".format(name, v))


def load_controls(fname):
    """Load and validate a controls file; choose a seed if there is none"""
    controls = load_json(fname)
    validate_controls(controls)
    if 'seed' not in controls:
        controls['seed'] = random.SystemRandom().randrange(2**32)
    return controls


def _attribute_value(name, entry, rng, fifo_state):
    if entry['func'] == 'fifo_loop':
        values = entry['input'][0]
        pos = fifo_state.get(name, 0)
        fifo_state[name] = pos + 1
        return values[pos % len(values)]
    return RM_FUNCTION[entry['func']](*entry['input'], rng=rng)


def generate_figure(controls, rng, fifo_state=None):
    """Choose one figure's values from validated controls and build it.
    rng: random.Random; fifo_state: dict of fifo_loop positions (kept by
    the caller across figures, the controls are never changed)"""
    if fifo_state is None:
        fifo_state = {}
    attributes = controls['attributes']
    values = {k: _attribute_value(k, attributes[k], rng, fifo_state)
              for k in sorted(attributes)}
    return build_figure(values)


def generate_figures(controls, count):
    """Return count figure values, reproducible from controls['seed']"""
    rng = random.Random(controls['seed'])
    fifo_state = {}
    return [generate_figure(controls, rng, fifo_state) for _ in range(count)]


# algorithms to mutate and combine pictures (not implemented yet)
def pic_merger(list_of_pics_figurelists):
    """Add and sort figures of  different pictures"""
    pass


def pic_shuffle(list_of_pics_figurelists):
    pass


class Figure(object):
    """ Figure creates SVG elements for the picture like rectangle, circle, triangle or lines """

    def __init__(self, figure, params):
        self.figure = figure
        if self.figure == 'line':
            self.mandatory_attribs = LINE_ATTRIBS
        else:
            self.mandatory_attribs = FIGURE_ATTRIBS
        self.params = params
        self.attribs = {}
        self.checked = self.set_and_check_mandatory_attributes()
        self.set_attributes()

    def set_and_check_mandatory_attributes(self):
        if not self.figure in FIGURES:
            return False
        ok = True
        for attr in self.mandatory_attribs:
            if not attr in self.params:
                ok = False
                print (self.figure, attr, ':\tnot defined.')
                break
        return ok

    def set_attributes(self):
        """The random/algorithm based SVG attributes creation is done here"""
        for attr in self.params:
            if (attr in self.mandatory_attribs) or (attr in SVG_ATTRIBS):
                v = self.params[attr]
                self.attribs[attr] = RM_FUNCTION[v[0]](*v[1])
        if 'transform' in self.params and not self.figure == 'line':
            self.attribs['transform'] = svg_rotate(\
                *[self.attribs[k] for k in ('x','y','width','height')],
                values = self.params['transform'])

    def attribs_to_string(self):
        return {k: str(v) for k, v in self.attribs.items()}


class SVGPicture(object):
    """SVGPicture creates the SVG Picture. Iz is the hull for the figures created
by the class Figure"""

    def __init__(self, params, pic_attribs=PIC_ATTRIBS):
        self.pic_attribs = dict(pic_attribs)
        self.params = params
        self.create_picture()


    def set_svg_root(self, template_id=4):
        #load the SVG-template to jinja2
        template = jinja2.Template(jinja2_template)
        self.pic_attribs['gen_params'] = self.params_to_json()
        svg_base = template.render(self.pic_attribs)
        # Create a basic SVG/XML root
        self.root = etree.fromstring(svg_base)


    def create_picture(self):
        self.set_svg_root()
        #for fig in self.params["figures"]:
        for i in range(self.params["nr_of_figures"]):
            f = self.params['figures']
            figure = RM_FUNCTION[f[0]](*f[1])
            self.root.append(etree.Element(figure,
                    attrib= Figure(figure, self.params).attribs_to_string()))
        self.fit_svg_circles()
        self.fit_svg_polygons()


    def fit_svg_circles(self):
        elem_circles = self.root.findall('circle')
        for e in elem_circles:
            if 'height' not in e.attrib: continue   # already fitted
            e.attrib['r'] = "{:0.2f}".format(max(float(e.attrib['height']),
                                                 float(e.attrib['width'])) / 2)
            e.attrib['cx'] = "{:0.2f}".format(float(e.attrib['x']) + float(e.attrib['r']))
            e.attrib['cy'] = "{:0.2f}".format(float(e.attrib['y']) + float(e.attrib['r']))
            etree.strip_attributes(e, 'x', 'y', 'width', 'height', 'transform')


    def fit_svg_polygons(self):
        elem_polygons = self.root.findall('polygon')
        for e in elem_polygons:
            if 'height' not in e.attrib: continue   # already fitted
            e.attrib['width'] = e.attrib['height']
            t = create_triangle(float(e.attrib['x']), float(e.attrib['y']) ,
                                max(float(e.attrib['height']), float(e.attrib['width'])))
            e.attrib['points'] = "{:0.2f},{:0.2f} {:0.2f},{:0.2f} {:0.2f},{:0.2f}".\
            format(*t[:-2])
            etree.strip_attributes(e, 'x', 'y', 'width', 'height')


    def add_id_to_svg_elems(self):
        def idplus1_func(a):
            return a + 1
        # only the generated figures; the background rect keeps its own id
        c = [e for e in self.root if e.tag in FIGURES]
        self.add_tag_to_svg_elems('id', idplus1_func, c)


    def add_figures(self, figures):
        for fig in figures:
            self.root.append(etree.Element(fig,
                    attrib= Figure(fig, self.params).attribs_to_string()))
        self.fit_svg_circles()
        self.fit_svg_polygons()


    def add_tag_to_svg_elems(self, tag, valfunc, elements):
        for i, e in enumerate(elements):
            e.attrib[tag] = str(valfunc(i))


    def copyright_to_xml(self):
        # append a copyriht information to the SVG output. Set x,y position etc.. 
        copyright = etree.SubElement(self.root, "text")
        copyright.text = "© d-j-w, Hamburg 2016 - " + timestamp()
        copyright.attrib['x'] = "1"
        copyright.attrib['y'] = "99"
        copyright.attrib['fill'] = "silver"
        copyright.attrib['style'] = "font-size:0.5mm"


    def xml_to_string(self):
        # convert the SVG/XML root to a string  
        return '<?xml version="1.0" standalone="no"?>\n' + \
            etree.tostring(self.root).decode('utf-8').replace('><', '>\n<')


    def params_to_json(self):
        # This has to be done  if the params changed BEFORE THE IMAGE IS STORED
        const_attrs = {}
        const_attrs['params'] = {k:v for k,v in self.params.items() if
                               not (isinstance(v, (tuple, list)) and len(v) > 0
                                    and v[0] == 'ar')}
        return json.dumps(const_attrs, separators=(',', ':'))


    def to_file(self, directory='svg', zip=True):
        #store image into a file and return the file name
        root = os.path.join(os.getcwd(), directory)
        os.makedirs(root, exist_ok=True)
        fname = os.path.join(root, 'pic-' + timestamp())
        if zip:
            fname += '.svgz'
            with open(fname, 'wb') as f:
                f.write(zip_data(self.xml_to_string()))
        else:
            fname += '.svg'
            with open(fname, 'wt') as f:
                f.write(self.xml_to_string())
        print(fname)
        return fname
