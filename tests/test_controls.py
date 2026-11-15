"""Acceptance tests for specs/001-controls-and-seeded-random.md"""
import copy
import json
import os
import random

import pytest
from lxml import etree

from gp_basics import (load_controls, validate_controls, generate_figures, figure_to_svg,
                       generate_figure)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRID = os.path.join(ROOT, 'controls_random.json')   # has box attributes for single figures


def write(tmp_path, data, name='c.json'):
    p = tmp_path / name
    p.write_text(json.dumps(data))
    return str(p)


def minimal(**attrs):
    a = {'shape': {'func': 'random_choice', 'input': [['rect', 'circle']]},
         'x': {'func': 'random_randint', 'input': [[0, 100]]},
         'y': {'func': 'random_randint', 'input': [[0, 100]]},
         'height': {'func': 'random_choice', 'input': [[5, 10]]},
         'width': {'func': 'random_choice', 'input': [[5, 10]]}}
    a.update(attrs)
    return {'format': 1, 'seed': 42, 'attributes': a}


# 1
def test_same_seed_same_figures():
    c = load_controls(GRID)
    assert generate_figures(c, 50) == generate_figures(c, 50)


# 2
def test_different_seed_different_figures():
    c = load_controls(GRID)
    d = copy.deepcopy(c)
    d['seed'] = c['seed'] + 1
    assert generate_figures(c, 50) != generate_figures(d, 50)


# 3
def test_key_order_does_not_matter(tmp_path):
    c = load_controls(GRID)
    reordered = dict(c)
    reordered['attributes'] = dict(reversed(list(c['attributes'].items())))
    c2 = load_controls(write(tmp_path, reordered))
    assert generate_figures(c, 30) == generate_figures(c2, 30)


# 4
def test_controls_not_changed():
    c = load_controls(GRID)
    before = copy.deepcopy(c)
    generate_figures(c, 100)
    assert c == before


# 5
def test_fifo_loop_cycles_and_restarts():
    c = minimal(shape={'func': 'random_choice', 'input': [['rect']]},
                x={'func': 'fifo_loop', 'input': [[1, 2, 3]]})
    validate_controls(c)
    xs = [f['attrs']['x'] for f in generate_figures(c, 5)]
    assert xs == ['1', '2', '3', '1', '2']
    xs2 = [f['attrs']['x'] for f in generate_figures(c, 2)]
    assert xs2 == ['1', '2']


# 6
def test_missing_seed_is_filled_in(tmp_path):
    data = minimal()
    del data['seed']
    c = load_controls(write(tmp_path, data))
    assert isinstance(c['seed'], int)
    first = generate_figures(c, 20)
    data['seed'] = c['seed']
    assert generate_figures(load_controls(write(tmp_path, data, 'd.json')), 20) == first


# 7
def test_global_random_has_no_effect():
    c = load_controls(GRID)
    random.seed(1)
    a = generate_figures(c, 30)
    random.seed(999)
    random.random()
    assert generate_figures(c, 30) == a


# 8
def test_grid_figures_are_valid_xml():
    c = load_controls(GRID)
    for f in generate_figures(c, 200):
        assert etree.fromstring(figure_to_svg(f)).tag in ('rect', 'circle', 'polygon', 'line')


def test_generate_figure_with_own_rng():
    c = load_controls(GRID)
    a = generate_figure(c, random.Random(5))
    assert a == generate_figure(c, random.Random(5))


# 9 - validation
def bad(mutator):
    c = minimal()
    mutator(c)
    return c


@pytest.mark.parametrize('mutator, name', [
    (lambda c: c.pop('format'), 'format'),
    (lambda c: c.update(format=2), 'format'),
    (lambda c: c.update(seed='12'), 'seed'),
    (lambda c: c.update(seed=True), 'seed'),
    (lambda c: c.pop('attributes'), 'attributes'),
    (lambda c: c['attributes'].pop('shape'), 'shape'),
    (lambda c: c['attributes'].update(colour={'func': 'random_choice', 'input': [['red']]}), 'colour'),
    (lambda c: c['attributes']['x'].pop('input'), 'x'),
    (lambda c: c['attributes']['x'].pop('func'), 'x'),
    (lambda c: c['attributes']['x'].update(extra=1), 'x'),
    (lambda c: c['attributes']['x'].update(func='random_gauss'), 'x'),
    (lambda c: c['attributes']['x'].update(input=[[1]]), 'x'),
    (lambda c: c['attributes']['x'].update(input=[[1, 'a']]), 'x'),
    (lambda c: c['attributes']['x'].update(input=[[9, 1]]), 'x'),
    (lambda c: c['attributes']['fill'] if False else c['attributes'].update(fill={'func': 'random_choice', 'input': [[]]}), 'fill'),
    (lambda c: c['attributes'].update(fill={'func': 'fifo_loop', 'input': [[]]}), 'fill'),
    (lambda c: c['attributes'].update(x={'func': 'random_randrange', 'input': [[]]}), 'x'),
    (lambda c: c['attributes'].update(x={'func': 'random_sample', 'input': [[[1, 2], 5]]}), 'x'),
    (lambda c: c['attributes'].update(shape={'func': 'random_choice', 'input': [['rect', 'hexagon']]}), 'shape'),
    (lambda c: c['attributes'].update(shape={'func': 'random_randint', 'input': [[0, 3]]}), 'shape'),
])
def test_validation_errors(tmp_path, mutator, name):
    with pytest.raises(ValueError, match=name):
        load_controls(write(tmp_path, bad(mutator)))


def test_valid_minimal_passes():
    validate_controls(minimal())
