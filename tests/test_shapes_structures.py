"""Acceptance tests for specs/005-more-shapes-and-structures.md"""
import math
import os
import random

import pytest
from lxml import etree

from gp_basics import (build_figure, generate_picture, load_controls,
                       make_picture, validate_controls)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOL = 0.011   # computed values are rounded to 2 decimals
GRID = {'type': 'grid', 'rows': 2, 'columns': 3}
SPIRAL = {'type': 'spiral', 'count': 9, 'rotations': 2, 'length': 40}
CIRCLES = {'type': 'circles', 'rings': 2, 'points_per_ring': 5, 'min_r': 5, 'max_r': 40}
HONEYCOMB = {'type': 'honeycomb', 'rows': 5, 'columns': 4}
WAVE = {'type': 'wave', 'columns': 8, 'waves': 2, 'amplitude': 10}
SUNFLOWER = {'type': 'sunflower', 'count': 60, 'max_r': 40}
PLACING = [GRID, SPIRAL, CIRCLES, HONEYCOMB, WAVE, SUNFLOWER]
BOXED = ['rect', 'circle', 'polygon', 'ellipse', 'ngon', 'star', 'arc']


def by_type(s):
    return s['type']


def ch(*values):
    return {'func': 'random_choice', 'input': [list(values)]}


def controls(structure, shapes, **attrs):
    c = {'format': 1, 'seed': 7, 'structure': structure,
         'attributes': {'shape': ch(*shapes), **attrs}}
    validate_controls(c)
    return c


def box(shape, x=0, y=0, width=10, height=10, **extra):
    return {'shape': shape, 'x': x, 'y': y, 'width': width, 'height': height, **extra}


def points(fig):
    return [tuple(float(n) for n in p.split(',')) for p in fig['attrs']['points'].split()]


def ends(fig):
    return [float(fig['attrs'][k]) for k in ('x1', 'y1', 'x2', 'y2')]


def rects(figs):
    return [[float(f['attrs'][k]) for k in ('x', 'y', 'width', 'height')] for f in figs]


def centres(figs):
    return [(x + w / 2, y + h / 2) for x, y, w, h in rects(figs)]


# ---- shapes
def test_ellipse_fills_box():
    f = build_figure(box('ellipse', 10, 20, 30, 40, transform=45))
    assert f == {'tag': 'ellipse', 'attrs': {
        'cx': '25', 'cy': '40', 'rx': '15', 'ry': '20', 'transform': 'rotate(45, 25, 40)'}}


def test_ngon_square_box_values():
    assert points(build_figure(box('ngon', sides=4))) == [(5, 0), (10, 5), (5, 10), (0, 5)]


def test_corner_counts_and_defaults():
    assert len(points(build_figure(box('ngon')))) == 6
    assert len(points(build_figure(box('ngon', sides=8)))) == 8
    assert len(points(build_figure(box('star')))) == 10
    assert len(points(build_figure(box('star', spikes=7)))) == 14
    assert build_figure(box('ngon'))['tag'] == build_figure(box('star'))['tag'] == 'polygon'


def test_ngon_and_star_touch_and_stay_in_box():
    rng = random.Random(1)
    for i in range(200):
        x, y, w, h = [rng.uniform(1, 50) for _ in range(4)]
        shape = ('ngon', 'star')[i % 2]
        ps = points(build_figure(box(shape, x, y, w, h, sides=rng.randint(3, 12),
                                     spikes=rng.randint(3, 12), inner=rng.uniform(.1, 1))))
        xs, ys = zip(*ps)
        assert x - TOL <= min(xs) and max(xs) <= x + w + TOL
        assert y - TOL <= min(ys) and max(ys) <= y + h + TOL
        assert (max(xs) - min(xs) == pytest.approx(w, abs=2 * TOL)
                or max(ys) - min(ys) == pytest.approx(h, abs=2 * TOL))


def test_star_inner_radius():
    ps = points(build_figure(box('star', 0, 0, 100, 100, spikes=4, inner=0.5)))
    r = [math.dist(p, (50, 50)) for p in ps]
    assert r[::2] == pytest.approx([50] * 4, abs=.02)
    assert r[1::2] == pytest.approx([25] * 4, abs=.02)


def test_arc_is_an_open_line():
    f = build_figure(box('arc', fill='red', opacity=.5, stroke='blue', transform=90,
                         **{'stroke-linecap': 'round'}))
    assert f == {'tag': 'path', 'attrs': {
        'd': 'M 0 5 A 5 5 0 0 1 5 0 A 5 5 0 0 1 10 5', 'fill': 'none', 'stroke': 'blue',
        'stroke-linecap': 'round', 'transform': 'rotate(90, 5, 5)'}}


def test_arc_full_circle():
    d = build_figure(box('arc', sweep=360))['attrs']['d']
    assert d == 'M 5 10 A 5 5 0 0 1 5 0 A 5 5 0 0 1 5 10'


# ---- lines in structures
def test_line_in_grid_runs_through_the_cell():
    figs = generate_picture(controls(GRID, ['line'], transform=ch(0)))
    assert len(figs) == 6
    assert ends(figs[0]) == pytest.approx([0, 25, 33.33, 25], abs=TOL)
    assert ends(figs[5]) == pytest.approx([66.67, 75, 100, 75], abs=TOL)
    assert all('transform' not in f['attrs'] for f in figs)


def test_line_rotation_like_svg_rotate():
    grid = {'type': 'grid', 'rows': 1, 'columns': 1}
    assert ends(generate_picture(controls(grid, ['line'], transform=ch(90)))[0]) == [50, 0, 50, 100]
    x1, y1, x2, y2 = ends(generate_picture(controls(grid, ['line'], transform=ch(45)))[0])
    assert x1 < 50 < x2 and y1 < 50 < y2


@pytest.mark.parametrize('structure', [SPIRAL, CIRCLES, WAVE, SUNFLOWER], ids=by_type)
def test_line_centred_on_point_needs_only_width(structure):
    lines = generate_picture(controls(structure, ['line'], width=ch(6), transform=ch(30)))
    dots = generate_picture(controls(structure, ['rect'], width=ch(6), height=ch(6)))
    assert len(lines) == len(dots)
    for f, (cx, cy) in zip(lines, centres(dots)):
        x1, y1, x2, y2 = ends(f)
        assert ((x1 + x2) / 2, (y1 + y2) / 2) == pytest.approx((cx, cy), abs=.02)
        assert math.dist((x1, y1), (x2, y2)) == pytest.approx(6, abs=.03)


@pytest.mark.parametrize('structure', PLACING, ids=by_type)
def test_every_shape_in_every_placing_structure(structure):
    for shape in BOXED + ['line']:
        c = controls(structure, [shape], width=ch(5), height=ch(4), transform=ch(0, 30))
        root = etree.fromstring(make_picture(c, 'T').encode())
        assert len(root) > 3


def test_line_without_width_is_refused():
    with pytest.raises(ValueError, match="'width'"):
        controls(SPIRAL, ['line'])


def test_filled_shape_still_needs_height():
    with pytest.raises(ValueError, match="'height'"):
        controls(SPIRAL, ['line', 'rect'], width=ch(3))


def test_line_points_are_replaced_by_the_structure():
    plain = controls(GRID, ['line'])
    given = controls(GRID, ['line'], x1=ch(1), y1=ch(1), x2=ch(2), y2=ch(2))
    assert generate_picture(plain) == generate_picture(given)


# ---- structures
def test_honeycomb():
    r = rects(generate_picture(controls(HONEYCOMB, ['rect'])))
    assert len(r) == 20
    w, h = r[0][2:]
    assert h == pytest.approx(w * 2 / math.sqrt(3), abs=.02)
    assert r[4][0] - r[0][0] == pytest.approx(w / 2, abs=.02)     # odd rows shifted
    assert r[8][0] == pytest.approx(r[0][0], abs=.02)
    assert r[4][1] - r[0][1] == pytest.approx(h * .75, abs=.02)
    for x, y, w, h in r:
        assert -TOL <= x and x + w <= 100 + 2 * TOL and -TOL <= y and y + h <= 100 + 2 * TOL


def test_honeycomb_hexagons_share_edges():
    figs = generate_picture(controls(HONEYCOMB, ['ngon']))
    first, right, below = (points(figs[i]) for i in (0, 1, 4))

    def shared(a, b):
        return sum(any(math.dist(p, q) < .05 for q in b) for p in a)
    assert shared(first, right) == shared(first, below) == 2


def test_honeycomb_area_and_too_small():
    area = [10, 20, 60, 50]
    for x, y, w, h in rects(generate_picture(controls({**HONEYCOMB, 'area': area}, ['rect']))):
        assert x >= 10 - TOL and y >= 20 - TOL
        assert x + w <= 60 + 2 * TOL and y + h <= 50 + 2 * TOL
    with pytest.raises(ValueError, match='honeycomb.*too small'):
        generate_picture(controls({'type': 'honeycomb', 'rows': 1, 'columns': 90000}, ['rect']))


def test_wave():
    one = {'type': 'wave', 'columns': 4, 'waves': 1, 'amplitude': 10}
    size = {'width': ch(2), 'height': ch(2)}
    c = centres(generate_picture(controls(one, ['rect'], **size)))
    a = 10 * math.sin(math.pi / 4)
    assert [p[0] for p in c] == [12.5, 37.5, 62.5, 87.5]
    assert [p[1] for p in c] == pytest.approx([50 - a, 50 - a, 50 + a, 50 + a], abs=TOL)
    c = centres(generate_picture(controls({**one, 'rows': 2, 'area': [0, 0, 40, 80]}, ['rect'], **size)))
    assert len(c) == 8
    assert [p[1] for p in c] == pytest.approx(
        [y + s * a for y in (20, 60) for s in (-1, -1, 1, 1)], abs=TOL)


def test_sunflower():
    c = centres(generate_picture(controls({**SUNFLOWER, 'centre': [40, 45]}, ['rect'],
                                          width=ch(2), height=ch(2))))
    r = [math.dist(p, (40, 45)) for p in c]
    assert len(r) == 60 and max(r) <= 40 + TOL and max(r) > 39
    assert all(a < b + .02 for a, b in zip(r, r[1:]))
    # evenly spread: no two figures close together
    assert min(math.dist(p, q) for i, p in enumerate(c) for q in c[:i]) > 5


# ---- checks
@pytest.mark.parametrize('name, value', [
    ('sides', 2), ('sides', 4.5), ('sides', '5'), ('spikes', 2), ('spikes', True),
    ('inner', 0), ('inner', 1.1), ('inner', float('nan')),
    ('sweep', 0), ('sweep', 361), ('sweep', 'half')])
def test_bad_shape_values(name, value):
    with pytest.raises(ValueError, match="'{}'".format(name)):
        controls(GRID, ['ngon'], **{name: ch(value)})


@pytest.mark.parametrize('shape', ['ellipse', 'ngon', 'star', 'arc'])
def test_new_shapes_need_a_box(shape):
    with pytest.raises(ValueError, match="'width'"):
        controls({'type': 'random'}, [shape], x=ch(1), y=ch(1), height=ch(1))


@pytest.mark.parametrize('structure, name', [
    ({'type': 'honeycomb', 'rows': 2}, 'columns'),
    ({'type': 'wave', 'columns': 5, 'waves': 1}, 'amplitude'),
    ({**WAVE, 'waves': 0}, 'waves'),
    ({**WAVE, 'amplitude': -1}, 'amplitude'),
    ({**WAVE, 'rows': 0}, 'rows'),
    ({**SUNFLOWER, 'max_r': 0}, 'max_r'),
    ({**SUNFLOWER, 'rings': 3}, 'rings')])
def test_bad_structures(structure, name):
    with pytest.raises(ValueError, match='structure.' + name):
        controls(structure, ['rect'], width=ch(1), height=ch(1))


@pytest.mark.parametrize('name', ['honeycomb', 'wave', 'sunflower'])
def test_example_files(name):
    c = load_controls(os.path.join(ROOT, 'controls_{}.json'.format(name)))
    assert c['structure']['type'] == name
    assert len(etree.fromstring(make_picture(c, 'T').encode())) > 3
