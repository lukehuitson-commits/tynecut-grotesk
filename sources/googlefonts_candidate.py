"""Make a local Google Fonts test pair with a square-ended SHRP default.

The installed default changes. The public fonts and specimen are untouched.
Use --keep-cut to isolate the STAT name change with the 28 degree default.
"""
import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import AxisTriple, instantiateVariableFont

from release94 import setname
from verify_ufo import reference, topology

ROOT = Path(__file__).resolve().parents[1]


def labels(font):
    stat = font['STAT'].table
    axes = stat.DesignAxisRecord.Axis
    entries = stat.AxisValueArray.AxisValue
    cuts = [r for r in entries if axes[r.AxisIndex].AxisTag == 'SHRP']
    assert [r.Value for r in cuts] == [0, 100]
    # The registry knows only one name for this axis, at zero.
    zero, sharp = cuts
    setname(font['name'], zero.ValueNameID, 'Default')
    zero.Flags = 2
    font['name'].removeNames(nameID=sharp.ValueNameID)
    entries.remove(sharp)
    stat.AxisValueCount = len(entries)


def verify(src, dest, keep_cut):
    with TTFont(src) as a, TTFont(dest) as b:
        assert a.getGlyphOrder() == b.getGlyphOrder()
        assert a.getBestCmap() == b.getBestCmap()
        assert a['avar'].segments == b['avar'].segments
        assert a['avar'].segments['SHRP'] == {-1: -1, 0: 0, 1: 1}
        axes = [axis.axisTag for axis in b['fvar'].axes]
        assert axes == ['wght', 'SHRP', 'opsz']
        axis = b['fvar'].axes[1]
        default = 100 if keep_cut else 0
        assert (axis.minValue, axis.defaultValue, axis.maxValue) == (0, default, 100)
        assert len(a['fvar'].instances) == len(b['fvar'].instances) == 7
        for old, new in zip(a['fvar'].instances, b['fvar'].instances):
            assert new.coordinates == dict(old.coordinates, SHRP=default)
        if keep_cut:
            for tag in a.reader.keys():
                if tag not in ('head', 'name', 'STAT'):
                    assert a.reader[tag] == b.reader[tag], tag
            return
        # On either side of the rebase, SHRP is linear in the same direction.
        # Compare both models at every joint in either support grid, plus the
        # entire integer slider at the default weight and optical size.
        knots = {tag: set() for tag in axes}
        for font, offset in [(a, 0), (b, 1)]:
            for variations in font['gvar'].variations.values():
                for v in variations:
                    for tag, tent in v.axes.items():
                        knots[tag].update(x - (offset if tag == 'SHRP' else 0) for x in tent)
        before = list(product(*(sorted(knots[tag]) for tag in axes)))
        before.extend((0, s / 100 - 1, 0) for s in range(101))
        after = [(w, s + 1, o) for w, s, o in before]
        for name in a.getGlyphOrder():
            assert topology(a['glyf'][name]) == topology(b['glyf'][name]), name
            delta = np.abs(reference(a, name, before) - reference(b, name, after))
            assert delta.max() < 1e-7, (name, delta.max())


def export(keep_cut):
    files = sorted((ROOT / 'fonts/ttf').glob('TynecutGrotesk*.ttf'))
    if len(files) != 2:
        raise ValueError('Expected both release styles')
    dest = ROOT / 'build' / ('googlefonts-cut' if keep_cut else 'googlefonts-square')
    with TemporaryDirectory() as tmp:
        for src in files:
            path = Path(tmp) / src.name
            with TTFont(src, recalcTimestamp=False, recalcBBoxes=False) as font:
                labels(font)
                if not keep_cut:
                    for instance in font['fvar'].instances:
                        instance.coordinates['SHRP'] = 0
                    instantiateVariableFont(font, {'SHRP': AxisTriple(0, 0, 100)},
                                            optimize=False, inplace=True)
                font.save(path)
            verify(src, path, keep_cut)
        dest.mkdir(parents=True, exist_ok=True)
        for src in files:
            (dest / src.name).write_bytes((Path(tmp) / src.name).read_bytes())
        print('Verified both test fonts in', dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep-cut', action='store_true', help='Keep the 28 degree default')
    if not __debug__:
        parser.error('Run without -O to enable the checks')
    export(parser.parse_args().keep_cut)
