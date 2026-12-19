"""Map the native mitre coordinates to the public Sharpness axis."""
from pathlib import Path
from tempfile import TemporaryDirectory
from fontTools.ttLib import TTFont
from fontTools.varLib.models import normalizeValue
from fontTools.misc.fixedTools import floatToFixed
from release94 import setname
from verify79 import parity

ROOT = Path(__file__).resolve().parents[1]



def remap(f):
    axes = f['fvar'].axes
    index = next(i for i, axis in enumerate(axes) if axis.axisTag == 'TCUT')
    cut = axes[index]
    assert (cut.minValue, cut.defaultValue, cut.maxValue) == (0, 28, 28)
    # gvar, avar, HVAR and layout deltas are indexed by axis order. Preserve
    # their normalized data exactly by leaving the corresponding tables lazy.
    assert all(not f.isLoaded(t) for t in ('avar', 'gvar', 'HVAR'))
    cut.axisTag = 'SHRP'
    cut.defaultValue = cut.maxValue = 100
    names = f['name']
    setname(names, cut.axisNameID, 'Sharpness')
    setname(names, 25, 'TynecutGroteskItalic' if f['head'].macStyle & 2 else 'TynecutGrotesk')
    for instance in f['fvar'].instances:
        assert instance.coordinates.pop('TCUT') == 28
        instance.coordinates['SHRP'] = 100
    stat = f['STAT'].table
    assert stat.DesignAxisRecord.Axis[index].AxisTag == 'TCUT'
    stat.DesignAxisRecord.Axis[index].AxisTag = 'SHRP'
    for point in stat.AxisValueArray.AxisValue:
        if point.AxisIndex == index:
            assert point.Format == 1 and point.Value in (0, 28)
            point.Value = 100 if point.Value else 0
            setname(names, point.ValueNameID, 'Sharp' if point.Value else 'Flat')


def verify(original, candidate):
    with TTFont(original) as a, TTFont(candidate) as b:
        assert set(a.keys()) == set(b.keys())
        for tag in a.reader.keys():
            if tag not in ('fvar', 'STAT', 'head', 'name'):
                assert a.reader[tag] == b.reader[tag], (tag, candidate)
        assert a.reader['head'][:8] + a.reader['head'][12:] == b.reader['head'][:8] + b.reader['head'][12:]
        assert list(b['avar'].segments) == ['wght', 'SHRP', 'opsz']
        assert b['avar'].segments['SHRP'] == a['avar'].segments['TCUT']
        assert [x.AxisTag for x in b['STAT'].table.DesignAxisRecord.Axis] == ['wght','SHRP','opsz','ital']
        for x in b['fvar'].instances:
            assert x.coordinates['SHRP'] == 100
        for pct in range(101):
            def coordinate(t, value):
                axis = t['fvar'].axes[1]
                support = (axis.minValue, axis.defaultValue, axis.maxValue)
                return floatToFixed(normalizeValue(value, support), 14)
            assert coordinate(a, 28 * pct / 100) == coordinate(b, pct)


def deliver(originals, root=ROOT):
    """Export a single family and verify both binary formats before delivery."""
    sources = sorted(originals.glob('TynecutGrotesk*.ttf'))
    if len(sources) != 2:
        raise RuntimeError('Expected one upright and one italic.')
    with TemporaryDirectory() as folder:
        stage = Path(folder)
        for path in sources:
            family = path.name.split('[')[0].removesuffix('-VF.ttf')
            target = stage / (family + '[SHRP,opsz,wght].ttf')
            with TTFont(path, lazy=True, recalcTimestamp=False, recalcBBoxes=False) as font:
                remap(font)
                font.save(target)
            verify(path, target)
            web = target.with_suffix('.woff2')
            with TTFont(target, recalcTimestamp=False, recalcBBoxes=False) as font:
                font.flavor = 'woff2'
                font.save(web)
            with TTFont(target) as a, TTFont(web) as b:
                parity(a, b)
            print(target.name, 'passed all 101 integer positions, variation table and web parity checks')
        for src in sorted(stage.iterdir()):
            dest = root / 'fonts' / src.suffix[1:] / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())
