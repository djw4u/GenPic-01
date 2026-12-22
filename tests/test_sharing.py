"""Acceptance tests for specs/006-interactive-notebook.md, part gp_basics"""
import gzip
import json
import os

import pytest
from lxml import etree

from gp_basics import (add_palette, controls_from_svg, fixed_values, generate_picture,
                       load_controls, load_palettes, make_picture, validate_controls)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ['grid', 'random', 'spiral', 'circles', 'lines', 'honeycomb', 'wave', 'sunflower']


def load(name):
    return load_controls(os.path.join(ROOT, 'controls_{}.json'.format(name)))


def ch(*values):
    return {'func': 'random_choice', 'input': [list(values)]}


# ---- author
def test_author_default_and_own():
    c = load('wave')
    assert etree.fromstring(make_picture(c, 'T').encode())[0].text == 'Picture by J. Wendt'
    c['canvas'] = {'author': 'Ada & Co <x>'}
    validate_controls(c)
    svg = make_picture(c, 'T')
    assert etree.fromstring(svg.encode())[0].text == 'Picture by Ada & Co <x>'
    assert 'Wendt' not in svg


@pytest.mark.parametrize('author', ['', 5, None, 'a\x0bb'])
def test_bad_author(author):
    c = load('wave')
    c['canvas']['author'] = author
    with pytest.raises(ValueError, match='canvas.author'):
        validate_controls(c)


# ---- own palette file
def test_add_palette_creates_an_own_file(tmp_path):
    own = str(tmp_path / 'my-palettes.json')
    assert add_palette(['navy', '#010203'], own) == 1
    assert add_palette(['gold'], own) == 2
    assert load_palettes(own) == {1: ['navy', '#010203'], 2: ['gold']}


def test_missing_default_palette_file_is_not_replaced(tmp_path, monkeypatch):
    monkeypatch.setattr('gp_basics.PALETTE_FILE', str(tmp_path / 'gone.json'))
    with pytest.raises(OSError):
        add_palette(['navy'])


# ---- controls from the bytes of a picture
@pytest.mark.parametrize('pack', [bytes, gzip.compress])
def test_controls_from_svg(pack):
    c = load('honeycomb')
    svg = make_picture(c, 'T')
    assert make_picture(controls_from_svg(pack(svg.encode())), 'T') == svg


@pytest.mark.parametrize('data', [
    b'', b'no svg', b'<svg xmlns="http://www.w3.org/2000/svg"/>', b'\x1f\x8bbroken',
    b'<svg xmlns="http://www.w3.org/2000/svg"><desc id="genpic-controls">{</desc></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><desc id="genpic-controls"/></svg>'])
def test_controls_from_other_files_give_a_clear_error(data):
    with pytest.raises(ValueError, match='photo.svg'):
        controls_from_svg(data, 'photo.svg')


# ---- keeping values while the seed changes
@pytest.mark.parametrize('name', NAMES)
def test_fixed_values_do_not_change_the_picture(name):
    c = load(name)
    before = generate_picture(c)
    c['attributes'].update(fixed_values(c, list(c['attributes'])))
    validate_controls(json.loads(json.dumps(c)))
    if name != 'lines':         # lines: the structure itself is random
        assert generate_picture(c) == before


def test_fixed_colours_stay_with_a_new_seed():
    c = load('spiral')
    fill = [f['attrs']['fill'] for f in generate_picture(c)]
    shapes = [f['tag'] for f in generate_picture(c)]
    c['attributes'].update(fixed_values(c, ['fill']))
    c['seed'] += 1
    again = generate_picture(c)
    assert [f['attrs']['fill'] for f in again] == fill
    assert [f['tag'] for f in again] != shapes


def test_fixed_values_skip_what_the_picture_does_not_choose():
    c = load('grid')
    c['attributes']['width'] = ch(5)        # set by the grid
    assert set(fixed_values(c, ['width', 'fill', 'sides'])) == {'fill'}


def test_fixed_values_with_shuffle():
    """Values belong to a place, not to the drawing order"""
    c = load('honeycomb')
    c['attributes']['shape'] = ch('rect')
    c['structure']['shuffle'] = True

    def by_place():
        return {(f['attrs']['x'], f['attrs']['y']): f['attrs']['fill']
                for f in generate_picture(c)}
    before = by_place()
    c['attributes'].update(fixed_values(c, ['fill']))
    c['seed'] += 1
    assert by_place() == before
