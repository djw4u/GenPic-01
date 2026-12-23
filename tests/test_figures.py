"""Acceptance tests for specs/002-figure-generation.md"""
import json
import random

import pytest
from lxml import etree

from gp_basics import (build_figure, figure_to_svg, generate_picture,
                       load_controls)

TOL = 0.01   # computed values are rounded to 2 decimals


def box(shape, x=0, y=0, width=10, height=10, **extra):
    v = {'shape': shape, 'x': x, 'y': y, 'width': width, 'height': height}
    v.update(extra)
    return v


def points(fig):
    return [tuple(float(n) for n in p.split(','))
            for p in fig['attrs']['points'].split()]


# 1
def test_rect_fills_box():
    f = build_figure(box('rect', 10, 20, 30, 40))
    assert f == {'tag': 'rect',
                 'attrs': {'x': '10', 'y': '20', 'width': '30', 'height': '40'}}


# 2, 3
@pytest.mark.parametrize('w, h, expected', [
    (20, 10, {'cx': '10', 'cy': '5', 'r': '5'}),
    (10, 10, {'cx': '5', 'cy': '5', 'r': '5'}),
])
def test_circle_centred_in_box(w, h, expected):
    f = build_figure(box('circle', 0, 0, w, h))
    assert f == {'tag': 'circle', 'attrs': expected}


# 4
def test_triangle_in_tall_box():
    f = build_figure(box('polygon', 0, 0, 10, 100))
    assert f['tag'] == 'polygon'
    assert f['attrs']['points'] == '0,45.67 10,45.67 5,54.33'


# 5
def test_triangle_in_wide_box():
    f = build_figure(box('polygon', 0, 0, 100, 10))
    assert f['attrs']['points'] == '44.23,0 55.77,0 50,10'


# 6
def test_random_boxes_contain_shapes():
    rng = random.Random(2)
    for _ in range(200):
        x, y = rng.uniform(-50, 50), rng.uniform(-50, 50)
        w, h = rng.uniform(0.5, 80), rng.uniform(0.5, 80)
        c = build_figure(box('circle', x, y, w, h))['attrs']
        cx, cy, r = float(c['cx']), float(c['cy']), float(c['r'])
        assert x - TOL <= cx - r and cx + r <= x + w + TOL
        assert y - TOL <= cy - r and cy + r <= y + h + TOL
        for px, py in points(build_figure(box('polygon', x, y, w, h))):
            assert x - TOL <= px <= x + w + TOL
            assert y - TOL <= py <= y + h + TOL


# 7
def test_rotation_around_box_centre():
    f = build_figure(box('rect', 0, 0, 10, 20, transform=90))
    assert f['attrs']['transform'] == 'rotate(90, 5, 10)'
    p = build_figure(box('polygon', 0, 0, 10, 20, transform=45))
    assert p['attrs']['transform'] == 'rotate(45, 5, 10)'
    assert 'transform' not in build_figure(box('rect', transform=0))['attrs']


# 8
def test_circle_and_line_never_rotated():
    assert 'transform' not in build_figure(box('circle', transform=90))['attrs']
    line = {'shape': 'line', 'x1': 0, 'y1': 0, 'x2': 5, 'y2': 5, 'transform': 90}
    assert 'transform' not in build_figure(line)['attrs']


# 9
def test_line_gets_only_line_and_stroke_attributes():
    line = {'shape': 'line', 'x1': 0, 'y1': 1, 'x2': 5, 'y2': 6,
            'fill': 'red', 'opacity': 0.5, 'x': 3, 'width': 4,
            'stroke': 'blue', 'stroke-width': 2, 'stroke-linecap': 'round',
            'stroke-opacity': 0.3, 'id': 'a'}
    assert build_figure(line) == {'tag': 'line', 'attrs': {
        'x1': '0', 'y1': '1', 'x2': '5', 'y2': '6', 'stroke': 'blue',
        'stroke-width': '2', 'stroke-linecap': 'round',
        'stroke-opacity': '0.3', 'id': 'a'}}


def test_filled_shapes_drop_line_attributes():
    f = build_figure(box('circle', fill='red', x1=3, **{'stroke-linecap': 'round'}))
    assert set(f['attrs']) == {'cx', 'cy', 'r', 'fill'}


# 10
def test_number_format():
    assert build_figure(box('circle', 0, 0, 5, 5))['attrs']['r'] == '2.5'
    assert build_figure(box('circle', 0, 0, 10, 10))['attrs']['r'] == '5'


# 11
def test_figure_to_svg_sorted_and_valid():
    s = figure_to_svg(build_figure(box('rect', 1, 2, 3, 4, fill='red')))
    e = etree.fromstring(s)
    assert e.tag == 'rect'
    assert list(e.attrib) == sorted(e.attrib)


# 13 - new validation rules
def write(tmp_path, attrs):
    p = tmp_path / 'c.json'
    p.write_text(json.dumps({'format': 1, 'seed': 1, 'attributes': attrs}))
    return str(p)


def ch(*values):
    return {'func': 'random_choice', 'input': [list(values)]}


BASE = {'shape': ch('rect'), 'x': ch(0), 'y': ch(0), 'width': ch(5), 'height': ch(5)}
LINE = {'shape': ch('line'), 'x1': ch(0), 'y1': ch(0), 'x2': ch(5), 'y2': ch(5)}


@pytest.mark.parametrize('attrs, name', [
    ({k: v for k, v in BASE.items() if k != 'width'}, 'width'),
    ({k: v for k, v in LINE.items() if k != 'y2'}, 'y2'),
    ({**BASE, 'shape': ch('rect', 'line')}, 'x1'),
    ({**BASE, 'height': ch(5, 0)}, 'height'),
    ({**BASE, 'width': {'func': 'random_randint', 'input': [[-3, 5]]}}, 'width'),
    ({**BASE, 'x': ch(1, 'a')}, 'x'),
    ({**BASE, 'transform': ch('90')}, 'transform'),
    ({**BASE, 'stroke-width': ch(True)}, 'stroke-width'),
    ({**BASE, 'opacity': ch(0.5, 1.5)}, 'opacity'),
    ({**BASE, 'stroke-opacity': ch(-0.1)}, 'stroke-opacity'),
    ({**BASE, 'x': {'func': 'random_sample', 'input': [[[1, 2], 1]]}}, 'x'),
])
def test_validation_errors(tmp_path, attrs, name):
    with pytest.raises(ValueError, match=name):
        load_controls(write(tmp_path, attrs))


def test_valid_line_and_rect_controls(tmp_path):
    load_controls(write(tmp_path, {**BASE, **LINE, 'shape': ch('rect', 'line'),
                                   'opacity': ch(0, 1),
                                   'width': {'func': 'random_randrange', 'input': [[1, 10, 3]]}}))


def test_figure_to_svg_escapes_values():
    e = etree.fromstring(figure_to_svg(build_figure(box('rect', id='a"&<b'))))
    assert e.get('id') == 'a"&<b'


# triangles in a grid fill their cell, elsewhere they stay equilateral
@pytest.mark.parametrize('rows, columns, expected', [
    (10, 10, '0,0 10,0 5,10'),
    (10, 5, '0,0 20,0 10,10'),
    (5, 10, '0,0 10,0 5,20'),
])
def test_grid_triangle_fills_cell(rows, columns, expected):
    figures = generate_picture({
        'format': 1, 'seed': 1, 'canvas': {'width': 100, 'height': 100},
        'structure': {'type': 'grid', 'rows': rows, 'columns': columns},
        'attributes': {'shape': ch('polygon')}})
    assert figures[0]['attrs']['points'] == expected


def test_triangle_outside_grid_stays_equilateral():
    figures = generate_picture({
        'format': 1, 'seed': 1, 'structure': {'type': 'random', 'count': 1},
        'attributes': {**BASE, 'shape': ch('polygon'), 'width': ch(10), 'height': ch(10)}})
    assert figures[0]['attrs']['points'] == '0,0.67 10,0.67 5,9.33'
