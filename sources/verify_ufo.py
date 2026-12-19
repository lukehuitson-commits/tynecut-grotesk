"""Check Tynecut's exported designspaces against the release variable fonts.

Read every GLIF and interpolate its actual coordinates at all grid vertices
and additional fractional positions. This tests the editable sources before
integer rounding by a font compiler. It does not build or modify any files.
"""

import argparse
from collections import defaultdict
from contextlib import ExitStack
from functools import lru_cache
from itertools import product
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.misc.roundTools import noRound
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOReader
from fontTools.varLib import _add_avar, load_designspace
from fontTools.varLib.models import VariationModel, supportScalar

from ufo_layout import Layout

ROOT = Path(__file__).resolve().parents[1]
TAGS = ('wght', 'SHRP', 'opsz')
EPSILON = 1e-7  # GLIF coordinates are written to nine decimal places.


def topology(glyph):
    if glyph.isComposite():
        return [part.glyphName for part in glyph.components]
    contours = []
    start = 0
    for end in getattr(glyph, 'endPtsOfContours', []):
        on = [flag & 1 for flag in glyph.flags[start:end + 1]]
        contours.append([('line' if on[i - 1] else 'qcurve') if v else None
                         for i, v in enumerate(on)])
        start = end + 1
    return contours


def read_layers(path, font, anchors):
    doc = DesignSpaceDocument.fromfile(path)
    design = load_designspace(doc, log_enabled=False)
    assert tuple(a.tag for a in doc.axes) == TAGS
    # Verify that even the flat part of the optical size map round-trips.
    check = TTFont()
    check['fvar'] = font['fvar']
    _add_avar(check, design.axes, design.axisMappings, list(TAGS))
    assert check.getTableData('avar') == font.reader['avar'], path

    codes = defaultdict(set)
    for code, name in font.getBestCmap().items():
        codes[name].add(code)
    glyf = font['glyf']
    shapes = {n: topology(glyf[n]) for n in font.getGlyphOrder()}
    layers = defaultdict(dict)
    seen = set()
    with ExitStack() as stack:
        readers = {}
        for src, loc in zip(doc.sources, design.normalized_master_locs):
            pos = tuple(loc[a.name] for a in doc.axes)
            assert pos not in seen, pos
            seen.add(pos)
            if src.filename not in readers:
                readers[src.filename] = stack.enter_context(UFOReader(path.parent / src.filename))
            layer = readers[src.filename].getGlyphSet(layerName=src.layerName)
            for name in layer.keys():
                glif = ElementTree.fromstring(layer.getGLIF(name))
                context = (name, pos)
                assert glif.get('name') == name, context
                assert {int(u.get('hex'), 16) for u in glif.findall('unicode')} == codes[name], context
                contours = glif.findall('outline/contour')
                parts = glif.findall('outline/component')
                if glyf[name].isComposite():
                    assert not contours and [p.get('base') for p in parts] == shapes[name], context
                    assert all(set(p.attrib) <= {'base', 'xOffset', 'yOffset'} for p in parts), context
                    assert all(p.get('base') in layer for p in parts), context
                    values = [float(p.get(k, '0')) for p in parts for k in ('xOffset', 'yOffset')]
                else:
                    assert not parts and [[p.get('type') for p in c] for c in contours] == shapes[name], context
                    values = [float(p.get(k)) for c in contours for p in c for k in ('x', 'y')]
                advance = glif.find('advance')
                values.append(0 if advance is None else float(advance.get('width', '0')))
                marks = glif.findall('anchor')
                assert [m.get('name') for m in marks] == [a[0] for a in anchors.get(name, ())], context
                values.extend(float(m.get(k)) for m in marks for k in ('x', 'y'))
                layers[name][pos] = values
    assert layers.keys() == shapes.keys(), path
    print(f'{path.name}: {sum(map(len, layers.values())):,} GLIFs, {len(seen)} locations', flush=True)
    return layers, seen


def probes(locations):
    axes = [sorted(set(axis)) for axis in zip(*locations)]
    tests = list(product(*axes))
    rng = np.random.default_rng(987)
    tests.extend(map(tuple, rng.uniform((-1, -1, -1), (1, 0, 0), (24, 3))))
    # Probe halfway between adjacent F2Dot14 weight breakpoints.
    tests.extend(((lo + hi) / 2, -.511, -.32) for lo, hi in zip(axes[0], axes[0][1:])
                 if hi - lo == 1 / 16384)
    return tests


def scalars(tests, supports):
    """Evaluate each one-dimensional tent once per distinct axis value."""
    result = np.ones((len(tests), len(supports)))
    for tag, values in zip(TAGS, zip(*tests)):
        tents = [s.get(tag, (0, 0, 0)) for s in supports]
        xs, ts = sorted(set(values)), sorted(set(tents))
        weights = np.array([[supportScalar({tag: x}, {tag: t}) for t in ts] for x in xs])
        rows = {x: i for i, x in enumerate(xs)}
        cols = {t: i for i, t in enumerate(ts)}
        result *= weights[np.ix_([rows[x] for x in values], [cols[t] for t in tents])]
    return result


def variation_store(font, store, tests):
    supports = [r.get_support(font['fvar'].axes) for r in store.VarRegionList.Region]
    weights = scalars(tests, supports)

    @lru_cache(None)
    def delta(index):
        if index is None:
            return np.zeros(len(tests))
        table = store.VarData[index >> 16]
        return np.einsum('ij,j->i', weights[:, table.VarRegionIndex], table.Item[index & 65535])

    return delta


def reference(font, name, tests):
    glyph = font['glyf'][name]
    if glyph.isComposite():
        assert all(c.getComponentInfo()[1][:4] == (1, 0, 0, 1) for c in glyph.components)
        points = [(c.x, c.y) for c in glyph.components]
    else:
        points = list(getattr(glyph, 'coordinates', []))
    width, bearing = font['hmtx'][name]
    assert bearing == getattr(glyph, 'xMin', 0)
    base = np.array([v for pt in points for v in pt] + [width], dtype=float)
    variations = font['gvar'].variations[name]
    if not variations:
        return np.broadcast_to(base, (len(tests), len(base)))
    # Tynecut has explicit deltas. The right phantom point carries the advance.
    deltas = np.array([v.coordinates for v in variations], dtype=float)
    assert not np.any(deltas[:, -4]), name
    deltas = np.column_stack((deltas[:, :-4].reshape(len(variations), -1), deltas[:, -3, 0]))
    return base + np.einsum('ij,jk->ik', scalars(tests, [v.axes for v in variations]), deltas)


def verify(font, path):
    anchors = Layout(font).anchors
    layers, locations = read_layers(path, font, anchors)
    tests = probes(locations)
    hvar = font['HVAR'].table
    advance = variation_store(font, hvar.VarStore, tests)
    anchor = variation_store(font, font['GDEF'].table.VarStore, tests)
    groups = defaultdict(list)
    for name, records in layers.items():
        groups[tuple(sorted(records))].append(name)
    peaks = defaultdict(float)

    def compare(label, actual, expected, tolerance=EPSILON):
        errors = np.abs(actual - expected)
        error = errors.max()
        if not error <= tolerance:
            i = np.unravel_index(errors.argmax(), errors.shape)[0]
            raise AssertionError(f'{name} {label} differs by {error} at {tests[i]}')
        peaks[label] = max(peaks[label], error)

    # Glyphs sharing a sparse grid also share a variation model.
    for grid, names in groups.items():
        assert set(grid) == set(product(*(set(axis) for axis in zip(*grid)))), names
        model = VariationModel([dict(zip(TAGS, pt)) for pt in grid], axisOrder=TAGS)
        weights = scalars(tests, model.supports)
        for name in names:
            masters = np.array([layers[name][pt] for pt in grid])
            deltas = model.getDeltas(masters, round=noRound)
            actual = np.einsum('ij,jk->ik', weights, deltas)
            ref = reference(font, name, tests)
            size = ref.shape[1]
            compare('geometry and width', actual[:, :size], ref)
            width = font['hmtx'][name][0] + advance(hvar.AdvWidthMap.mapping[name])
            compare('HVAR', actual[:, size - 1], width)
            if name in anchors:
                columns = []
                for _, x, dx, y, dy in anchors[name]:
                    columns.extend([x + anchor(dx), y + anchor(dy)])
                # UFO anchors use integer font units.
                compare('anchors', actual[:, size:], np.column_stack(columns), .5 + EPSILON)
    print(f'PASS {len(layers)} glyphs at {len(tests)} settings. Maximum errors in font units:')
    for label, value in peaks.items():
        print(f'  {label}: {value:.6g}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'sources/ufo')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O so structural checks are enabled.')
    fonts = sorted((ROOT / 'fonts/ttf').glob('TynecutGrotesk*.ttf'))
    if len(fonts) != 2:
        parser.error('Expected two release fonts in fonts/ttf.')
    for ttf in fonts:
        with TTFont(ttf) as font:
            verify(font, args.input / (ttf.name.split('[')[0] + '.designspace'))
