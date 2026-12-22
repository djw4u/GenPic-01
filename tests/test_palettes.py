"""Acceptance tests for specs/004-palettes.md"""
import copy
import json
import os
import random
import shutil

import pytest

from gp_basics import (load_palettes, get_palette, random_palette, generate_palette,
                       add_palette, palette_to_html, is_color, resolve_palettes,
                       load_controls, validate_controls, generate_picture,
                       make_picture, save_picture, load_picture_controls,
                       generate_figures, picture_to_svg, SVG_COLOR_NAMES)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALETTES = os.path.join(ROOT, 'color-palettes.json')
WHEN = '20000101-0000-00000000'


def ch(*values):
    return {'func': 'random_choice', 'input': [list(values)]}


def ref(r, func='random_choice'):
    return {'func': func, 'input': [r]}


def controls(seed=7, canvas=None, **attrs):
    a = {'shape': ch('rect', 'circle'), 'width': ch(4, 6), 'height': ch(4, 6),
         'x': {'func': 'random_randint', 'input': [[0, 90]]},
         'y': {'func': 'random_randint', 'input': [[0, 90]]}}
    a.update(attrs)
    c = {'format': 1, 'seed': seed, 'structure': {'type': 'random', 'count': 30},
         'attributes': a}
    if canvas:
        c['canvas'] = canvas
    return c


def write(tmp_path, data, name='c.json'):
    p = tmp_path / name
    p.write_text(json.dumps(data))
    return str(p)


def fills(figs):
    return {f['attrs']['fill'] for f in figs}


# 1
def test_palette_by_number(tmp_path):
    c = load_controls(write(tmp_path, controls(fill=ref({'palette': 3}))))
    assert c['attributes']['fill']['input'][0]['colors'] == get_palette(3)
    assert fills(generate_picture(c)) <= set(get_palette(3))


def test_fifo_loop_palette(tmp_path):
    c = load_controls(write(tmp_path, controls(fill=ref({'palette': 1}, 'fifo_loop'))))
    figs = generate_picture(c)
    assert [f['attrs']['fill'] for f in figs[:8]] == get_palette(1) * 2


# 2
def test_random_palette_uses_seed(tmp_path):
    def chosen(seed):
        c = load_controls(write(tmp_path, controls(seed, fill=ref({'palette': 'random'}))))
        r = c['attributes']['fill']['input'][0]
        assert r['colors'] == get_palette(r['chosen'])
        return r['chosen']
    assert chosen(5) == chosen(5)
    assert len({chosen(s) for s in range(8)}) > 1


# 3
def test_generated_palette(tmp_path):
    r = {'palette': {'generate': 12, 'steps': [13, 17, 23]}}
    a = load_controls(write(tmp_path, controls(fill=ref(r))))
    b = load_controls(write(tmp_path, controls(fill=ref(r)), 'd.json'))
    colors = a['attributes']['fill']['input'][0]['colors']
    assert colors == b['attributes']['fill']['input'][0]['colors']
    assert len(colors) == 12
    for c in colors:
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        assert [v % s for v, s in zip(rgb, (13, 17, 23))] == [0, 0, 0]
    other = load_controls(write(tmp_path, controls(8, fill=ref(r)), 'e.json'))
    assert other['attributes']['fill']['input'][0]['colors'] != colors


# 4
def test_take(tmp_path):
    c = load_controls(write(tmp_path, controls(fill=ref({'palette': 535, 'take': [10, 20]}))))
    assert c['attributes']['fill']['input'][0]['colors'] == get_palette(535)[10:20]


# 5
def test_resolved_colors_are_not_looked_up_again(tmp_path):
    pal = str(tmp_path / 'pal.json')
    shutil.copy(PALETTES, pal)
    c = load_controls(write(tmp_path, controls(fill=ref({'palette': 3}))), palette_file=pal)
    svg = make_picture(c, WHEN)
    fname = save_picture(svg, str(tmp_path / 'out'))
    data = json.load(open(pal))
    data['3'] = ['#000000']
    with open(pal, 'w') as f:
        json.dump(data, f)
    again = load_picture_controls(fname, palette_file=pal)
    assert make_picture(again, WHEN) == svg


# 6
@pytest.mark.parametrize('r', [{'palette': 3}, {'palette': 'random'},
                               {'palette': {'generate': 6}}])
def test_reference_draws_like_hand_written_colours(tmp_path, r):
    """resolving uses its own generator: same colours -> same figures"""
    pal = load_controls(write(tmp_path, controls(fill=ref(r))))
    colors = pal['attributes']['fill']['input'][0]['colors']
    hand = load_controls(write(tmp_path, controls(fill=ch(*colors)), 'd.json'))
    assert generate_picture(pal) == generate_picture(hand)


# 7
def test_background_reference(tmp_path):
    c = load_controls(write(tmp_path, controls(canvas={'background': {
        'fill': {'palette': 3, 'index': 2}}})))
    bg = c['canvas']['background']['fill']
    assert bg['color'] == get_palette(3)[2]
    assert 'fill="{}"'.format(bg['color']) in make_picture(c, WHEN)
    r = load_controls(write(tmp_path, controls(canvas={'background': {
        'fill': {'palette': 3}}}), 'd.json'))
    assert r['canvas']['background']['fill']['color'] in get_palette(3)


def test_make_picture_resolves_itself():
    c = controls(fill=ref({'palette': 'random'}))
    validate_controls(c)
    svg = make_picture(c, WHEN)
    resolved = resolve_palettes(c)
    assert 'colors' not in c['attributes']['fill']['input'][0]   # input untouched
    assert make_picture(resolved, WHEN) == svg
    assert fills(generate_picture(c)) <= set(resolved['attributes']['fill']['input'][0]['colors'])


# 8
def test_palette_file():
    p = load_palettes()
    assert len(p) == 776
    assert all(is_color(c) for colors in p.values() for c in colors)
    assert get_palette(535) == p[535]
    assert len(SVG_COLOR_NAMES) == 147


def test_get_palette_unknown():
    with pytest.raises(ValueError, match='553'):
        get_palette(553)


def test_random_and_generate_helpers():
    n, colors = random_palette(random.Random(1))
    assert colors == get_palette(n)
    g = generate_palette(5, random.Random(1))
    assert len(g) == 5 and all(is_color(c) for c in g)


def test_is_color():
    assert is_color('#ABCdef') and is_color('aliceblue')
    assert not is_color('#ABC') and not is_color('blau') and not is_color(3)


# 9
def test_add_palette(tmp_path):
    pal = str(tmp_path / 'pal.json')
    shutil.copy(PALETTES, pal)
    before = load_palettes(pal)
    n = add_palette(['#010203', 'navy'], pal)
    assert n == 825
    after = load_palettes(pal)
    assert after[825] == ['#010203', 'navy']
    assert {k: v for k, v in after.items() if k != 825} == before
    lines = open(pal).read().splitlines()
    assert len(lines) == 777
    assert lines[-1] == '"825": ["#010203", "navy"]}'
    with pytest.raises(ValueError):
        add_palette(['nocolor'], pal)


# 10
def test_palette_to_html():
    html = palette_to_html([3, ['#010203', 'navy']])
    for c in get_palette(3) + ['#010203', 'navy']:
        assert html.count('>' + c + '<') == 1


# 11
@pytest.mark.parametrize('attrs, canvas, name', [
    ({'opacity': ref({'palette': 3})}, None, 'opacity'),
    ({'fill': {'func': 'random_sample', 'input': [[{'palette': 3}, 2]]}}, None, 'fill'),
    ({'fill': ref({'palette': 553})}, None, 'fill'),
    ({'fill': ref({'palette': 'any'})}, None, 'fill'),
    ({'fill': ref({'palette': {'generate': 0}})}, None, 'fill'),
    ({'fill': ref({'palette': {'generate': 3, 'steps': [1, 2]}})}, None, 'fill'),
    ({'fill': ref({'palette': {'generate': 3, 'steps': [1, 2, 256]}})}, None, 'fill'),
    ({'stroke': ref({'palette': 3, 'take': [2, 9]})}, None, 'stroke'),
    ({'stroke': ref({'palette': 3, 'take': [2, 2]})}, None, 'stroke'),
    ({'fill': ref({'palette': 3, 'colors': []})}, None, 'fill'),
    ({'fill': ref({'palette': 3, 'colors': ['#12']})}, None, 'fill'),
    ({'fill': ref({'palette': 3, 'shade': 1})}, None, 'fill'),
    ({'fill': ch('#123456', 'rot')}, None, 'fill'),
    ({'stroke': ch(5)}, None, 'stroke'),
    ({}, {'background': {'fill': {'palette': 3, 'index': 9}}}, 'fill'),
    ({}, {'background': {'fill': 'bluish'}}, 'fill'),
    ({}, {'background': {'stroke': {'palette': 3}}}, 'stroke'),
])
def test_validation_errors(tmp_path, attrs, canvas, name):
    with pytest.raises(ValueError, match=name):
        load_controls(write(tmp_path, controls(canvas=canvas, **attrs)))


# 12
@pytest.mark.parametrize('name', ['controls_grid.json', 'controls_random.json',
                                  'controls_spiral.json', 'controls_circles.json',
                                  'controls_lines.json'])
def test_examples_resolved(name):
    c = load_controls(os.path.join(ROOT, name))
    text = json.dumps(c)
    assert '"palette"' not in text or '"colors"' in text
    make_picture(c, WHEN)


def test_example_files_use_references():
    raw = json.load(open(os.path.join(ROOT, 'controls_random.json')))
    assert raw['attributes']['fill']['input'][0]['palette']['generate'] == 12
    raw = json.load(open(os.path.join(ROOT, 'controls_spiral.json')))
    assert raw['attributes']['fill']['input'][0] == {'palette': 'random'}


def test_add_palette_takes_any_iterable(tmp_path):
    pal = str(tmp_path / 'pal.json')
    shutil.copy(PALETTES, pal)
    n = add_palette((c for c in ['#010203', 'navy']), pal)
    assert get_palette(n, pal) == ['#010203', 'navy']


def test_add_palette_keeps_file_when_writing_fails(tmp_path, monkeypatch):
    pal = tmp_path / 'pal.json'
    shutil.copy(PALETTES, pal)
    before = pal.read_bytes()

    def fail(*args, **kwargs):
        raise OSError('disk full')
    monkeypatch.setattr('gp_basics.json.dumps', fail)
    with pytest.raises(OSError):
        add_palette(['navy'], str(pal))
    assert pal.read_bytes() == before
    assert os.listdir(tmp_path) == ['pal.json']


def small_file(tmp_path, **palettes):
    p = tmp_path / 'small.json'
    p.write_text(json.dumps({k.lstrip('p'): v for k, v in palettes.items()}))
    return str(p)


# random palettes must be long enough for take and index
@pytest.mark.parametrize('seed', range(40))
def test_random_palette_is_long_enough(seed):
    c = controls(seed, fill=ref({'palette': 'random', 'take': [0, 5]}),
                 canvas={'background': {'fill': {'palette': 'random', 'index': 4}}})
    validate_controls(c)
    r = resolve_palettes(c)
    assert len(r['attributes']['fill']['input'][0]['colors']) == 5
    assert is_color(r['canvas']['background']['fill']['color'])


def test_random_palette_keeps_picks_that_fit():
    """a seed whose first pick is long enough still gives that palette"""
    for seed in range(40):
        first = random.Random('{}:palette:fill'.format(seed)).choice(sorted(load_palettes()))
        if len(get_palette(first)) >= 5:
            r = resolve_palettes(controls(seed, fill=ref({'palette': 'random', 'take': [0, 5]})))
            assert r['attributes']['fill']['input'][0]['chosen'] == first


@pytest.mark.parametrize('bg', [{'palette': 'random', 'index': 500},
                                {'palette': 'random', 'take': [0, 500]},
                                {'palette': 'random', 'take': [0, 2], 'index': 2}])
def test_random_palette_impossible_length(bg):
    c = controls(canvas={'background': {'fill': bg}})
    with pytest.raises(ValueError, match='canvas.background.fill'):
        validate_controls(c)
    with pytest.raises(ValueError, match='canvas.background.fill'):
        make_picture(c, WHEN)


# a resolved reference that is edited must not silently keep its old colours
@pytest.mark.parametrize('change', [{'palette': 1}, {'take': [0, 2]}])
def test_edited_reference_is_refused(change):
    c = resolve_palettes(controls(fill=ref({'palette': 3})))
    c['attributes']['fill']['input'][0].update(change)
    for f in (validate_controls, resolve_palettes, make_picture):
        with pytest.raises(ValueError, match="'fill'.*changed"):
            f(c)


def test_edited_background_index_is_refused():
    c = resolve_palettes(controls(canvas={'background': {'fill': {'palette': 3, 'index': 0}}}))
    c['canvas']['background']['fill']['index'] = 2
    for f in (validate_controls, resolve_palettes, make_picture):
        with pytest.raises(ValueError, match='canvas.background.fill.*changed'):
            f(c)


def test_replaced_reference_is_resolved_again():
    c = resolve_palettes(controls(fill=ref({'palette': 3})))
    c['attributes']['fill']['input'] = [{'palette': 1}]
    validate_controls(c)
    assert resolve_palettes(c)['attributes']['fill']['input'][0]['colors'] == get_palette(1)


def test_references_without_source_still_work():
    """pictures saved before 'source' existed are remade unchanged"""
    old = {'palette': 3, 'colors': get_palette(3)}
    c = controls(fill=ref(old))
    validate_controls(c)
    assert resolve_palettes(c) == c


# own palette file
def test_own_palette_file_is_used_everywhere(tmp_path):
    pal = small_file(tmp_path, p3=['#000001', '#000002'], p900=['#000003'])
    c = controls(fill=ref({'palette': 3}), stroke=ref({'palette': 900}))
    validate_controls(c, pal)
    want = {'#000001', '#000002'}
    assert fills(generate_picture(c, palette_file=pal)) == want
    assert fills(generate_figures(c, 30, palette_file=pal)) == want
    svg = make_picture(c, WHEN, palette_file=pal)
    assert svg == make_picture(resolve_palettes(c, pal), WHEN)
    assert picture_to_svg(c, generate_picture(c, pal), WHEN, palette_file=pal) == svg


def test_unknown_palette_when_resolving_names_attribute():
    with pytest.raises(ValueError, match="'fill'.*553"):
        make_picture(controls(fill=ref({'palette': 553})), WHEN)


def test_add_palette_starts_an_empty_file(tmp_path):
    pal = small_file(tmp_path)
    assert add_palette(['navy'], pal) == 1
    assert load_palettes(pal) == {1: ['navy']}


def test_named_colours_are_readable_in_html():
    """names have their own white label, whatever the swatch colour is"""
    html = palette_to_html([['black']])
    assert 'background-color:black' in html
    assert '<span style="background-color:white;color:black">black</span>' in html
