"""Acceptance tests for specs/003-picture-structures.md"""
import copy
import json
import os

import pytest
from lxml import etree

from gp_basics import (load_controls, validate_controls, generate_picture,
                       picture_to_svg, make_picture, save_picture,
                       load_picture_controls, generate_figures)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = '{http://www.w3.org/2000/svg}'
EXAMPLES = ['controls_grid.json', 'controls_random.json', 'controls_spiral.json',
            'controls_circles.json', 'controls_lines.json']
WHEN = '20000101-0000-00000000'


def ch(*values):
    return {'func': 'random_choice', 'input': [list(values)]}


def controls(structure=None, canvas=None, **attrs):
    a = {'shape': ch('rect', 'circle', 'polygon'), 'width': ch(4, 6),
         'height': ch(4, 6), 'x': ch(10, 20), 'y': ch(30, 40),
         'fill': ch('#123456', '#ABCDEF')}
    a.update(attrs)
    c = {'format': 1, 'seed': 7, 'attributes': a}
    if structure is not None:
        c['structure'] = structure
    if canvas is not None:
        c['canvas'] = canvas
    validate_controls(c)
    return c


def flat(points):
    return [c for p in points for c in p]


def boxes(figs):
    return [tuple(float(f['attrs'][k]) for k in ('x', 'y', 'width', 'height'))
            for f in figs]


def write(tmp_path, data):
    p = tmp_path / 'c.json'
    p.write_text(json.dumps(data))
    return str(p)


# 1
def test_same_controls_same_picture():
    c = load_controls(os.path.join(ROOT, 'controls_grid.json'))
    assert make_picture(c, WHEN) == make_picture(c, WHEN)


# 2
@pytest.mark.parametrize('compressed', [False, True])
def test_picture_can_be_made_again_from_file(tmp_path, compressed):
    c = load_controls(os.path.join(ROOT, 'controls_spiral.json'))
    svg = make_picture(c, WHEN)
    fname = save_picture(svg, str(tmp_path / 'out'), compressed=compressed)
    assert fname.endswith('.svgz' if compressed else '.svg')
    assert make_picture(load_picture_controls(fname), WHEN) == svg


# 3
def test_chosen_seed_is_stored(tmp_path):
    data = controls({'type': 'random', 'count': 10})
    del data['seed']
    c = load_controls(write(tmp_path, data))
    svg = make_picture(c, WHEN)
    back = load_picture_controls(save_picture(svg, str(tmp_path)))
    assert back['seed'] == c['seed']
    assert make_picture(back, WHEN) == svg


# 4
def test_grid_cells_row_by_row():
    c = controls({'type': 'grid', 'rows': 3, 'columns': 2},
                 {'width': 100, 'height': 60}, shape=ch('rect'))
    assert boxes(generate_picture(c)) == [
        (0, 0, 50, 20), (50, 0, 50, 20),
        (0, 20, 50, 20), (50, 20, 50, 20),
        (0, 40, 50, 20), (50, 40, 50, 20)]


def test_grid_without_box_attributes():
    c = {'format': 1, 'seed': 1, 'structure': {'type': 'grid', 'rows': 2, 'columns': 2},
         'attributes': {'shape': ch('rect')}}
    validate_controls(c)
    assert len(generate_picture(c)) == 4


# 5
def test_grid_area():
    c = controls({'type': 'grid', 'rows': 4, 'columns': 3, 'area': [10, 20, 40, 80]},
                 shape=ch('rect'))
    for x, y, w, h in boxes(generate_picture(c)):
        assert 10 <= x and x + w <= 40.01 and 20 <= y and y + h <= 80.01


# 6
def test_spiral_and_circle_centres():
    from gp_basics import spiral_points, circles
    sp = controls({'type': 'spiral', 'count': 20, 'rotations': 2, 'length': 40},
                  shape=ch('rect'))
    figs = generate_picture(sp)
    assert len(figs) == 20
    expected = [(round(50 + px, 2), round(50 + py, 2)) for px, py in spiral_points(2, 40, 20)]
    got = [(round(x + w / 2, 2), round(y + h / 2, 2)) for x, y, w, h in boxes(figs)]
    assert flat(got) == pytest.approx(flat(expected), abs=0.02)

    ci = controls({'type': 'circles', 'rings': 3, 'points_per_ring': 8,
                   'min_r': 10, 'max_r': 40, 'centre': [30, 60]}, shape=ch('rect'))
    figs = generate_picture(ci)
    assert len(figs) == 24
    expected = [(30 + px, 60 + py) for px, py in circles(3, 10, 40, 8)]
    got = [(x + w / 2, y + h / 2) for x, y, w, h in boxes(figs)]
    assert flat(got) == pytest.approx(flat(expected), abs=0.02)


def test_spiral_circle_shapes_are_centred_too():
    c = controls({'type': 'spiral', 'count': 30, 'rotations': 1, 'length': 30},
                 shape=ch('circle'))
    expected = [(50 + px, 50 + py) for px, py in
                __import__('gp_basics').spiral_points(1, 30, 30)]
    got = [(float(f['attrs']['cx']), float(f['attrs']['cy'])) for f in generate_picture(c)]
    assert flat(got) == pytest.approx(flat(expected), abs=0.02)


# 7
def test_lines():
    c = {'format': 1, 'seed': 3,
         'structure': {'type': 'lines', 'count': 200, 'origins': 5,
                       'origin_area': [0, 0, 10, 10], 'target_area': [50, 50, 100, 100]},
         'attributes': {'shape': ch('line'), 'stroke': ch('red')}}
    validate_controls(c)
    figs = generate_picture(c)
    assert len(figs) == 200
    starts = {(f['attrs']['x1'], f['attrs']['y1']) for f in figs}
    assert len(starts) <= 5
    for f in figs:
        a = {k: float(v) for k, v in f['attrs'].items() if k[0] in 'xy'}
        assert 0 <= a['x1'] <= 10 and 0 <= a['y1'] <= 10
        assert 50 <= a['x2'] <= 100 and 50 <= a['y2'] <= 100


# 8
def test_random():
    c = controls({'type': 'random', 'count': 40}, shape=ch('rect'))
    figs = generate_picture(c)
    assert len(figs) == 40
    for x, y, w, h in boxes(figs):
        assert x in (10, 20) and y in (30, 40) and w in (4, 6) and h in (4, 6)


def test_default_structure_is_random_50():
    assert len(generate_picture(controls())) == 50


# 9
def test_shuffle():
    plain = controls({'type': 'grid', 'rows': 4, 'columns': 4}, shape=ch('rect'))
    mixed = copy.deepcopy(plain)
    mixed['structure']['shuffle'] = True
    a, b = boxes(generate_picture(plain)), boxes(generate_picture(mixed))
    assert sorted(a) == sorted(b) and a != b
    assert boxes(generate_picture(mixed)) == b


# 10, 13
def test_svg_document():
    c = controls({'type': 'random', 'count': 5},
                 {'width': 200, 'height': 120, 'size': ['20in', '12in']})
    root = etree.fromstring(make_picture(c, WHEN).encode())
    assert root.tag == NS + 'svg'
    assert all(e.tag.startswith(NS) for e in root.iter())
    assert root.get('viewBox') == '0 0 200 120'
    assert (root.get('width'), root.get('height')) == ('20in', '12in')
    kids = list(root)
    assert [e.tag for e in kids[:3]] == [NS + 'desc', NS + 'desc', NS + 'rect']
    assert kids[1].get('id') == 'genpic-controls'
    assert json.loads(kids[1].text) == c
    bg = kids[2]
    assert bg.get('id') == 'bg' and bg.get('fill') == 'white'
    assert bg.get('stroke') == 'goldenrod'      # default kept for missing keys
    assert len(kids) == 3 + 5


def test_canvas_defaults():
    root = etree.fromstring(make_picture(controls({'type': 'random', 'count': 1}), WHEN).encode())
    assert root.get('viewBox') == '0 0 100 100'
    assert root.get('width') == '21in'


def test_partial_background():
    c = controls({'type': 'random', 'count': 1}, {'background': {'fill': 'black'}})
    bg = etree.fromstring(make_picture(c, WHEN).encode())[2]
    assert bg.get('fill') == 'black' and bg.get('stroke') == 'goldenrod'


# 11
def test_copyright_with_creation_timestamp():
    c = controls({'type': 'random', 'count': 1}, {'copyright': '© d-j-w, Hamburg 2016'})
    text = etree.fromstring(make_picture(c, WHEN).encode())[-1]
    assert text.tag == NS + 'text'
    assert text.text == '© d-j-w, Hamburg 2016 - ' + WHEN
    now = etree.fromstring(make_picture(c).encode())[-1].text
    assert now.startswith('© d-j-w, Hamburg 2016 - 20') and now != text.text


def test_no_copyright_no_text():
    root = etree.fromstring(make_picture(controls({'type': 'random', 'count': 1}), WHEN).encode())
    assert root[-1].tag != NS + 'text'


# 12
def test_ids():
    figs = generate_picture(controls({'type': 'random', 'count': 4}))
    assert [f['attrs']['id'] for f in figs] == ['f1', 'f2', 'f3', 'f4']
    own = controls({'type': 'random', 'count': 2}, id=ch('mine'))
    assert [f['attrs']['id'] for f in generate_picture(own)] == ['mine', 'mine']


# 14
@pytest.mark.parametrize('extra, name', [
    ({'canvas': {'colour': 'red'}}, 'colour'),
    ({'canvas': {'width': 0}}, 'width'),
    ({'canvas': {'height': 'big'}}, 'height'),
    ({'canvas': {'size': '21in'}}, 'size'),
    ({'canvas': {'background': {'fill': 3}}}, 'fill'),
    ({'canvas': {'background': {'shadow': 1}}}, 'shadow'),
    ({'canvas': {'copyright': 2016}}, 'copyright'),
    ({'structure': {'type': 'hexgrid'}}, 'type'),
    ({'structure': {'count': 5}}, 'type'),
    ({'structure': {'type': 'random', 'rows': 3}}, 'rows'),
    ({'structure': {'type': 'random', 'count': 0}}, 'count'),
    ({'structure': {'type': 'grid', 'rows': 2.5, 'columns': 2}}, 'rows'),
    ({'structure': {'type': 'grid', 'rows': 2}}, 'columns'),
    ({'structure': {'type': 'grid', 'rows': 2, 'columns': 2, 'area': [0, 0, 10]}}, 'area'),
    ({'structure': {'type': 'grid', 'rows': 2, 'columns': 2, 'area': [10, 0, 5, 10]}}, 'area'),
    ({'structure': {'type': 'spiral', 'count': 5, 'rotations': 0, 'length': 9}}, 'rotations'),
    ({'structure': {'type': 'spiral', 'count': 5, 'rotations': 1, 'length': 9, 'centre': [1]}}, 'centre'),
    ({'structure': {'type': 'circles', 'rings': 2, 'points_per_ring': 4, 'min_r': 9, 'max_r': 3}}, 'min_r'),
    ({'structure': {'type': 'circles', 'rings': 2, 'points_per_ring': -4, 'min_r': 1, 'max_r': 3}}, 'points_per_ring'),
    ({'structure': {'type': 'lines', 'count': 5, 'origins': 2}}, 'line'),
    ({'structure': {'type': 'random', 'shuffle': 'yes'}}, 'shuffle'),
])
def test_validation_errors(tmp_path, extra, name):
    data = controls()
    data.update(extra)
    with pytest.raises(ValueError, match=name):
        load_controls(write(tmp_path, data))


def test_spiral_needs_width_not_x(tmp_path):
    base = {'format': 1, 'seed': 1,
            'structure': {'type': 'spiral', 'count': 5, 'rotations': 1, 'length': 9}}
    load_controls(write(tmp_path, {**base, 'attributes': {
        'shape': ch('rect'), 'width': ch(3), 'height': ch(3)}}))
    with pytest.raises(ValueError, match='width'):
        load_controls(write(tmp_path, {**base, 'attributes': {
            'shape': ch('rect'), 'height': ch(3)}}))


# 15
@pytest.mark.parametrize('name', EXAMPLES)
def test_example_files(name):
    c = load_controls(os.path.join(ROOT, name))
    root = etree.fromstring(make_picture(c, WHEN).encode())
    assert root.tag == NS + 'svg'
    assert len(root) > 3


# line figures have no box, so structures that place boxes cannot place them
@pytest.mark.parametrize('structure', [
    {'type': 'grid', 'rows': 2, 'columns': 2},
    {'type': 'spiral', 'count': 3, 'rotations': 1, 'length': 9},
    {'type': 'circles', 'rings': 1, 'points_per_ring': 3, 'min_r': 1, 'max_r': 3},
])
@pytest.mark.parametrize('shapes', [['line'], ['rect', 'line']])
def test_box_structures_reject_lines(structure, shapes):
    with pytest.raises(ValueError, match='structure {}: .*line'.format(structure['type'])):
        controls(structure, shape=ch(*shapes),
                 x1=ch(0), y1=ch(0), x2=ch(5), y2=ch(5))


def test_missing_seed_gives_clear_error():
    c = controls({'type': 'random', 'count': 2})
    del c['seed']
    for make in (generate_picture, make_picture, lambda c: generate_figures(c, 2)):
        with pytest.raises(ValueError, match='seed'):
            make(c)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), float('-inf')])
def test_numbers_must_be_finite(value):
    with pytest.raises(ValueError, match='width'):
        controls(width=ch(value))
    with pytest.raises(ValueError, match='canvas.width'):
        controls(canvas={'width': value})
    with pytest.raises(ValueError, match='centre'):
        controls({'type': 'spiral', 'count': 3, 'rotations': 1, 'length': 9,
                  'centre': [value, 0]})


# values that would give an invalid or empty SVG
@pytest.mark.parametrize('kwargs, name', [
    ({'id': ch('')}, "'id'"),
    ({'id': ch(None)}, "'id'"),
    ({'id': ch('a\x0bb')}, "'id'"),
    ({'id': {'func': 'random_sample', 'input': [[['a', 'b'], 1]]}}, "'id'.*random_sample"),
    ({'stroke-linecap': ch('rond')}, "'stroke-linecap'"),
    ({'stroke-width': ch(-3)}, "'stroke-width'"),
    ({'canvas': {'background': {'opacity': 5}}}, 'canvas.background.opacity'),
    ({'canvas': {'background': {'stroke-opacity': -0.1}}}, 'canvas.background.stroke-opacity'),
    ({'canvas': {'background': {'stroke-width': -1}}}, 'canvas.background.stroke-width'),
    ({'canvas': {'size': ['', '21in']}}, 'canvas.size'),
    ({'canvas': {'size': ['21in', 'abc']}}, 'canvas.size'),
    ({'canvas': {'size': ['0in', '21in']}}, 'canvas.size'),
    ({'canvas': {'copyright': 'a\x0bb'}}, 'canvas.copyright'),
    ({'structure': {'type': []}}, 'structure.type'),
])
def test_values_that_break_the_svg_are_refused(kwargs, name):
    with pytest.raises(ValueError, match=name):
        controls(**kwargs)


@pytest.mark.parametrize('size', ['21in', '100', '12.5cm', '.5in', '100%', '300px'])
def test_valid_sizes(size):
    controls(canvas={'size': [size, size]})


def test_grid_cells_too_small_to_draw():
    c = controls({'type': 'grid', 'rows': 1, 'columns': 250}, {'width': 1, 'height': 1})
    with pytest.raises(ValueError, match='structure.*too small'):
        generate_picture(c)
