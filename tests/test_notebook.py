"""Acceptance tests for specs/006-interactive-notebook.md, part gp_notebook"""
import copy
import base64
import gzip
import json
import os
import re
import shutil

import pytest
from IPython.core.interactiveshell import InteractiveShell

from gp_basics import (STRUCTURE_KEYS, FIGURES, controls_from_svg, generate_picture,
                       load_controls, load_palettes, make_picture, validate_controls)
import gp_notebook as nb
from gp_notebook import Studio, example, example_files

EXAMPLES = sorted(example_files())
KINDS = sorted(STRUCTURE_KEYS)


@pytest.fixture(autouse=True)
def in_empty_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def pics(controls):
    return generate_picture(controls)


def attr(figs, name):
    return [f['attrs'].get(name) for f in figs]


# ================= plain functions
def test_all_example_files_are_found():
    assert EXAMPLES == sorted(['grid', 'random', 'spiral', 'circles', 'lines',
                               'honeycomb', 'wave', 'sunflower'])


@pytest.mark.parametrize('name', EXAMPLES)
@pytest.mark.parametrize('kind', KINDS)
def test_every_example_works_with_every_structure(name, kind):
    c = load_controls(example_files()[name])
    before = copy.deepcopy(c)
    n = nb.with_structure(c, kind)
    validate_controls(n)
    assert n['structure']['type'] == kind and len(pics(n)) > 5
    assert c == before
    for key, lo, hi, step, value in nb.structure_fields(n):
        assert lo <= value <= hi, key


@pytest.mark.parametrize('kind', [k for k in KINDS if k != 'lines'])
@pytest.mark.parametrize('shape', FIGURES)
def test_every_shape_works_with_every_structure(kind, shape):
    c = nb.with_structure(load_controls(example_files()['circles']), kind)
    n = nb.with_shapes(c, [shape])
    validate_controls(n)
    figs = pics(n)
    if shape in ('line', 'arc'):
        assert all(attr(figs, 'stroke'))        # visible
    for name, lo, hi, step, (a, b) in nb.attribute_fields(n):
        assert lo <= a <= b <= hi, name


def test_small_canvas():
    c = load_controls(example_files()['wave'])
    c['canvas'].update(width=20, height=10)
    for kind in KINDS:
        n = nb.with_structure(c, kind)
        validate_controls(n)
        pics(n)


def test_fields_reach_values_beyond_the_usual_range():
    c = load_controls(example_files()['lines'])
    count = [f for f in nb.structure_fields(c) if f[0] == 'count'][0]
    assert count[4] == 2300 <= count[2]


def test_range_entry():
    assert nb.range_entry(3, 3, 1) == {'func': 'random_choice', 'input': [[3]]}
    assert nb.range_entry(2.5, 4, .5) == {'func': 'random_choice', 'input': [[2.5, 3, 3.5, 4]]}


def test_new_seed_brings_new_random_palette_unless_kept():
    c = load_controls(example_files()['spiral'])
    ref = lambda c: c['attributes']['fill']['input'][0]
    assert ref(c)['palette'] == 'random'
    other = [ref(nb.with_seed(c, s))['chosen'] for s in range(5)]
    assert len(set(other)) > 1
    assert ref(nb.with_seed(c, 99, keep=['fill']))['colors'] == ref(c)['colors']
    assert nb.with_seed(nb.with_seed(c, 99), c['seed']) == c


def test_example_helper():
    c = example({'type': 'sunflower', 'count': 9, 'max_r': 40}, seed=3, shape=['star'],
                width=4, height=4, stroke_width=1)
    assert c['attributes']['stroke-width'] == {'func': 'random_choice', 'input': [[1]]}
    assert len(pics(c)) == 9
    with pytest.raises(ValueError, match='widht'):
        example({'type': 'random'}, shape='rect', widht=3)


def test_show_leaves_the_picture_unchanged():
    svg = make_picture(load_controls(example_files()['grid']))
    assert 'viewBox="0 0 100 100"' in nb.show(svg, '300px').data


def test_png():
    svg = make_picture(load_controls(example_files()['wave']))
    data = nb.svg_to_png(svg, 300)
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    assert int.from_bytes(data[16:20], 'big') == int.from_bytes(data[20:24], 'big') == 300


# ================= panel
@pytest.mark.parametrize('name', EXAMPLES)
def test_panel_shows_the_picture_of_the_file(name):
    s = Studio(name)
    c = load_controls(example_files()[name])
    assert s.controls == c and pics(s.controls) == pics(c)
    assert make_picture(controls_from_svg(s.svg.encode()), 'T') == make_picture(c, 'T')


def test_starting_the_panel_writes_nothing(tmp_path):
    s = Studio()
    s.new_button.click()
    s.sheet_button.click()
    assert os.listdir(tmp_path) == []


def test_panel_controls_make_the_same_picture_in_code():
    s = Studio('grid')
    s.sliders['rows'].value = 5
    s.kind.value = 'spiral'
    s.shapes['star'].value = True
    s.new_button.click()
    c = json.loads(json.dumps(s.controls))
    assert make_picture(c, 'T') == make_picture(controls_from_svg(s.svg.encode()), 'T')


def test_sliders_follow_the_structure():
    s = Studio('grid')
    assert set(s.sliders) == {'rows', 'columns'}
    s.kind.value = 'spiral'
    assert set(s.sliders) == {'count', 'rotations', 'length'}
    s.sliders['count'].value = 33
    assert len(pics(s.controls)) == 33


def test_new_picture_changes_only_the_seed():
    s = Studio('honeycomb')
    before = s.controls
    s.new_button.click()
    after = s.controls
    assert after['seed'] != before['seed'] and s.seed.value == after['seed']
    before['seed'] = after['seed']
    assert before == after
    s.seed.value = 5
    assert s.controls == load_controls(example_files()['honeycomb'])


def test_undo():
    s = Studio('grid')
    start = s.controls
    assert s.undo_button.disabled
    s.kind.value = 'wave'
    s.shapes['ellipse'].value = True
    s.undo_button.click()
    assert s.kind.value == 'wave' and not s.shapes['ellipse'].value
    s.undo_button.click()
    assert s.controls == start and s.kind.value == 'grid' and s.undo_button.disabled


def test_dragging_a_slider_is_one_undo_step(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(nb.time, 'monotonic', lambda: now[0])
    s = Studio('grid')
    for v in (11, 10, 9):
        s.sliders['rows'].value = v
        now[0] += .1
    now[0] += 5
    s.sliders['rows'].value = 3
    s.undo_button.click()
    assert s.sliders['rows'].value == 9
    s.undo_button.click()
    assert s.sliders['rows'].value == 12


def test_invalid_values_give_a_message_and_keep_the_picture():
    s = Studio('circles')
    svg = s.svg
    s.sliders['min_r'].value = 90
    assert 'min_r' in s.message.value and s.svg == svg
    assert s.save_button.disabled and s.png_button.disabled
    s.sliders['max_r'].value = 95
    assert s.svg != svg and 'min_r' not in s.message.value and not s.save_button.disabled


def test_no_shape_chosen():
    s = Studio('circles')
    for box in s.shapes.values():
        box.value = False
    assert 'at least one shape' in s.message.value
    s.shapes['star'].value = True
    assert {f['tag'] for f in pics(s.controls)} == {'polygon'}


def test_lines_structure_and_back():
    s = Studio('grid')
    s.kind.value = 'lines'
    assert all(b.disabled for b in s.shapes.values()) and s.shapes['line'].value
    s.kind.value = 'grid'
    assert not any(b.disabled for b in s.shapes.values())
    s.shapes['rect'].value = True
    assert {f['tag'] for f in pics(s.controls)} == {'line', 'rect'}


# ---- keeping
def test_ticking_keep_does_not_change_the_picture():
    s = Studio('wave')
    svg = pics(s.controls)
    s.keep['Colours'].value = True
    assert pics(s.controls) == svg


@pytest.mark.parametrize('kept, same, other', [
    ('Colours', 'fill', 'width'), ('Sizes and rotation', 'width', 'fill')])
def test_keep(kept, same, other):
    s = Studio('spiral')
    s.shapes['circle'].value = s.shapes['polygon'].value = False
    before = pics(s.controls)
    s.keep[kept].value = True
    for _ in range(3):
        s.new_button.click()
        after = pics(s.controls)
        assert attr(after, same) == attr(before, same)
        assert attr(after, other) != attr(before, other)
    s.keep[kept].value = False
    s.new_button.click()
    assert attr(pics(s.controls), same) != attr(before, same)


def test_changing_a_kept_attribute_wins():
    s = Studio('spiral')
    s.keep['Sizes and rotation'].value = True
    s.new_button.click()
    s.ranges['width'].value = (9, 9)
    s.shapes['circle'].value = s.shapes['polygon'].value = False
    assert set(attr(pics(s.controls), 'width')) == {'9'}


def test_keep_positions_only_for_random():
    s = Studio('grid')
    assert s.keep['Positions'].layout.display == 'none'
    s.kind.value = 'random'
    assert s.keep['Positions'].layout.display != 'none'


# ---- contact sheet
def test_contact_sheet():
    s = Studio('sunflower')
    assert s.take_buttons == []
    s.sheet_button.click()
    assert len(s.take_buttons) == 9
    start = s.controls
    s.take_buttons[4].click()
    fourth = s.controls
    assert fourth['seed'] != start['seed'] and s.seed.value == fourth['seed']
    s.take_buttons[5].click()
    assert s.controls['seed'] != fourth['seed']
    s.undo_button.click()
    assert s.controls == fourth


def test_contact_sheet_respects_keep():
    s = Studio('spiral')
    fill = attr(pics(s.controls), 'fill')
    s.keep['Colours'].value = True
    s.sheet_button.click()
    s.take_buttons[0].click()
    assert attr(pics(s.controls), 'fill') == fill


# ---- colours
def test_palette_browser():
    s = Studio('grid')
    s.colour_count.value = (9, 20)
    shown = [n for n, _ in s.palette_rows]
    assert shown == [533, 534, 535, 824]        # 20 means 20 or more
    s.use_buttons[0].click()
    assert s.controls['attributes']['fill']['input'][0]['palette'] == 533
    s.target.value = 'stroke'
    s.use_buttons[3].click()
    assert s.controls['attributes']['stroke']['input'][0]['palette'] == 824
    assert s.controls['attributes']['fill']['input'][0]['palette'] == 533


def test_palette_pages():
    s = Studio('grid')
    first = [n for n, _ in s.palette_rows]
    s.next_button.click()
    second = [n for n, _ in s.palette_rows]
    assert len(first) == len(second) == nb.PALETTES_PER_PAGE and not set(first) & set(second)
    s.previous_button.click()
    assert [n for n, _ in s.palette_rows] == first and s.previous_button.disabled


def test_random_colours_and_own_palettes(tmp_path):
    s = Studio('grid')
    s.random_count.value = 7
    s.random_button.click()
    colours = s.controls['attributes']['fill']['input'][0]
    assert len(colours) == 7
    s.keep_palette_button.click()
    assert load_palettes(str(tmp_path / 'my-palettes.json')) == {1: colours}
    s.source.value = 'own'
    assert s.palette_rows == [(1, colours)]
    s.random_button.click()
    s.use_buttons[0].click()
    assert s.controls['attributes']['fill']['input'][0] == colours


def test_no_own_palettes_yet():
    s = Studio('grid')
    s.source.value = 'own'
    assert s.palette_rows == [] and s.use_buttons == []


def test_other_palette_for_each_picture():
    s = Studio('grid')
    s.each.value = True
    ref = s.controls['attributes']['fill']['input'][0]
    assert ref['palette'] == 'random'
    seen = set()
    for _ in range(4):
        s.new_button.click()
        seen.add(s.controls['attributes']['fill']['input'][0]['chosen'])
    assert len(seen) > 1
    before = pics(s.controls)
    s.each.value = False
    assert pics(s.controls) == before
    assert s.controls['attributes']['fill']['input'][0]['palette'] != 'random'


def test_background():
    s = Studio('grid')
    s.background.value = '#102030'
    assert s.controls['canvas']['background']['fill'] == '#102030'


def test_line_pictures_offer_the_outline_colour():
    assert Studio('lines').target.value == 'stroke'


# ---- name, saving, opening
def test_author_starts_with_j_wendt():
    s = Studio('grid')
    assert s.author.value == 'J. Wendt' and 'd-j-w' in s.copyright.value
    s.author.value = 'Ada'
    assert 'Picture by Ada<' in s.svg and 'Wendt' not in s.svg and 'd-j-w' not in s.svg
    assert s.copyright.value.startswith('© Ada 20')
    s.example.value = 'wave'                    # stays for the next picture
    assert s.author.value == 'Ada' and 'd-j-w' not in s.svg
    s.copyright.value = ''
    assert 'copyright' not in s.controls['canvas']


def test_author_as_argument():
    s = Studio('wave', author='Ada')
    assert 'Picture by Ada<' in s.svg and s.undo_button.disabled


def test_save_svg_and_png(tmp_path):
    s = Studio('wave')
    s.save_button.click()
    name, = os.listdir(tmp_path / 'svg')
    assert name.endswith('.svg') and name in s.message.value and 'download=' in s.message.value
    s.folder.value = 'mine'
    s.png_width.value = 400
    s.png_button.click()
    name, = os.listdir(tmp_path / 'mine')
    assert name.endswith('.png')


def test_folder_that_cannot_be_written(tmp_path):
    (tmp_path / 'file').write_text('x')
    s = Studio('wave')
    s.folder.value = 'file'
    s.save_button.click()
    assert 'file' in s.message.value and 'download=' not in s.message.value


@pytest.mark.parametrize('pack', [bytes, gzip.compress])
def test_open_a_saved_picture(pack):
    svg = make_picture(load_controls(example_files()['sunflower']))
    s = Studio('grid')
    s.open_picture('mine.svg', pack(svg.encode()))
    assert s.controls == controls_from_svg(svg.encode()) and s.kind.value == 'sunflower'
    s.undo_button.click()
    assert s.kind.value == 'grid'


def test_open_something_else():
    s = Studio('grid')
    before = s.controls
    s.open_picture('<b>photo.svg', b'<svg/>')
    assert '&lt;b&gt;photo.svg' in s.message.value and '<b>photo' not in s.message.value
    assert s.controls == before


def test_controls_text():
    s = Studio('grid')
    s.show_controls.value = True
    assert json.loads(s.controls_text.value) == s.controls
    s.sliders['rows'].value = 4
    assert json.loads(s.controls_text.value)['structure']['rows'] == 4


# ---- on a web page (spec 006, step 4)
def test_web_panel_offers_downloads_and_writes_no_pictures(tmp_path):
    s = Studio('wave', web=True)
    assert s.folder.layout.display == 'none'
    s.png_width.value = 300
    for button, mime, start in ((s.save_button, 'image/svg+xml', b'<?xml'),
                                (s.png_button, 'image/png', b'\x89PNG')):
        button.click()
        name, uri = re.search('download="(.*?)" href="(.*?)"', s.message.value).groups()
        assert re.fullmatch(r'pic-[0-9-]+[.](svg|png)', name)
        assert uri.startswith('data:{};base64,'.format(mime))
        assert base64.b64decode(uri.split(',')[1]).startswith(start)
        assert 'Saved as' not in s.message.value
    assert os.listdir(tmp_path) == []


def test_web_panel_says_how_long_own_palettes_last():
    s = Studio('grid', web=True)
    s.keep_palette_button.click()
    assert 'until this page is closed' in s.message.value


# ================= notebooks
ROOT = os.path.dirname(os.path.abspath(nb.__file__))
NOTEBOOKS = ['genpic-app.ipynb', 'generate-SVG-01.ipynb', 'generate-SVG-02-examples.ipynb', 'generate-SVG-03-palettes.ipynb']


@pytest.mark.parametrize('name', NOTEBOOKS)
def test_run_all_writes_no_files(name, tmp_path):
    """All cells of the notebook run in a fresh copy of the project"""
    for f in os.listdir(ROOT):
        if f.endswith('.json'):
            shutil.copy(os.path.join(ROOT, f), tmp_path)
    before = {f: (tmp_path / f).read_bytes() for f in os.listdir(tmp_path)}
    with open(os.path.join(ROOT, name), encoding='utf-8') as f:
        cells = json.load(f)['cells']
    shell = InteractiveShell.instance()
    code = [''.join(c['source']) for c in cells if c['cell_type'] == 'code']
    assert code
    for c in code:
        shell.run_cell(c).raise_error()
    assert {f: (tmp_path / f).read_bytes() for f in os.listdir(tmp_path)} == before


def test_binder_uses_the_tested_versions():
    """binder/requirements.txt names the versions of uv.lock"""
    with open(os.path.join(ROOT, 'uv.lock'), encoding='utf-8') as f:
        locked = re.findall(r'name = "(.*?)"\nversion = "(.*?)"', f.read())
    with open(os.path.join(ROOT, 'binder', 'requirements.txt'), encoding='utf-8') as f:
        wanted = [tuple(line.split('==')) for line in f.read().split('\n')
                  if line and not line.startswith('#')]
    assert {n for n, _ in wanted} == {'ipywidgets', 'lxml', 'resvg-py', 'voila'}
    assert set(wanted) <= set(locked)
