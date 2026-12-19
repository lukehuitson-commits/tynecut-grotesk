"""Centre existing equals and comparison signs on the variable plus advance.

Call apply(f) on each 8,000-unit font before conversion to the release grid.
Running this module directly checks the inputs and both output formats.
"""
from itertools import product
from pathlib import Path
from fontTools.ttLib import TTFont


def apply(f):
    assert f['head'].unitsPerEm == 8000
    cmap = f.getBestCmap()
    plus = cmap[ord('+')]
    metrics = f['hmtx']
    changes = f['gvar'].variations
    advance_map = f['HVAR'].table.AdvWidthMap.mapping
    # Plus and the three signs use identical advance supports. Additional
    # tuples vary outlines only and must keep their existing deltas.
    def widths(name):
        rows = {}
        for v in changes[name]:
            if not v.coordinates[-3][0]:
                continue
            key = tuple(sorted(v.axes.items()))
            assert key not in rows
            rows[key] = v
        return rows
    reference = widths(plus)
    advance = metrics[plus][0]
    for c in '=<>':
        name = cmap[ord(c)]
        g = f['glyf'][name]
        assert not g.isComposite()
        delta = advance - metrics[name][0]
        assert delta % 2 == 0
        # Equal added space on each side retains optical centring in
        # the italic, where the bounding box is offset by the slant.
        g.coordinates.translate((delta//2, 0))
        g.recalcBounds(f['glyf'])
        metrics[name] = advance, g.xMin
        rows = widths(name)
        assert rows.keys() == reference.keys()
        for key,v in rows.items():
            target = reference[key].coordinates[-3]
            delta = target[0] - v.coordinates[-3][0]
            assert delta % 2 == 0 and v.coordinates[-4] == (0,0)
            if delta:
                pts = [(x+delta//2, y) for x,y in v.coordinates[:-4]]
                v.coordinates = pts + v.coordinates[-4:]
                v.coordinates[-3] = target
        advance_map[name] = advance_map[plus]


def check(before,after):
    from core90 import Master
    ratio = before['head'].unitsPerEm / after['head'].unitsPerEm
    tol = 1e-5 if ratio == 1 else .761
    count = 0
    for loc in product((300,350,400,500,600,700,800,900),(0,14,28),
                       (7.5,8.25,9,9.75,10.5,12,13.5,15,16)):
        original,updated = (Master(font,*loc) for font in (before,after))
        for c in '=<>':
            assert abs(updated.width(c) - updated.width('+')) < 1e-5, (c,loc)
            shift = (original.width('+') - original.width(c))/2
            a = original.glyph(c)
            b = updated.glyph(c)
            assert a.endPtsOfContours == b.endPtsOfContours and a.flags == b.flags
            for (x,y),(px,py) in zip(a.coordinates,b.coordinates):
                assert max(abs(px-(x+shift)/ratio), abs(py-y/ratio)) < tol, (c,loc)
            count += 1
    return count


def test():
    from grid95 import convert
    from kern76 import save
    dest = Path('qa96/math')
    dest.mkdir(exist_ok=True,parents=True)
    for path in sorted(Path('FullPrecision').glob('*.ttf')):
        with TTFont(path,recalcTimestamp=False) as f,TTFont(path) as ref:
            apply(f)
            assert f['GPOS'].compile(f)==ref['GPOS'].compile(ref)
            print(path.name,check(ref,f),'source checks passed',flush=True)
            source = dest/('original-grid-'+path.name)
            f.save(source)
            with TTFont(source,recalcTimestamp=False) as small:
                convert(f,small)
                save(small,dest/path.stem)
            for ext in ('.ttf','.woff2'):
                p = dest/(path.stem+ext)
                with TTFont(p) as rendered:
                    print(p.name,check(ref,rendered),'export checks passed',flush=True)


if __name__=='__main__':
    test()
