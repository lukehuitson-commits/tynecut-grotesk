"""Check scaled geometry, composites, advance variations and desktop/web parity."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.varLib.models import supportScalar
from verify79 import parity
from family90 import data_row, support_key
from grid95 import key,knots,coords
from terminal90 import CORNERS

def find(folder,name):
    matches=[folder/(name+s+'.ttf') for s in ('-VF','[TCUT,opsz,wght]')]
    p,=[p for p in matches if p.exists()]
    return p

def values(f,n,axes):
    # Reconstruct the saved file independently using its decoded tuple support
    # regions, including all projected combinations of intermediate peaks.
    base=coords(f,n)
    vs=f['gvar'].variations.get(n,[])
    if not vs:return base[None,:]
    tensor=np.asarray([v.coordinates for v in vs],dtype=np.float64).reshape(len(vs),-1)
    for tag,domain in zip(('wght','TCUT','opsz'),axes):
        projection=np.array([[supportScalar({tag:x},{tag:v.axes[tag]}) if tag in v.axes else 1.
                              for v in vs] for x in domain])
        if tag=='wght':factors=projection
        else:factors=(factors[:,None,:]*projection[None,:,:]).reshape(-1,len(vs))
    return base+np.einsum('ik,kj->ij',factors,tensor)

def verify_g_bowl(font, drawings):
    # Check every vertex, including the optical-size breakpoints between
    # the small and display drawings. A coincident pair of rounded gvar
    # supports can leave the default outline correct but distort a join.
    xy = drawings[:, :-8].reshape(-1, 151, 2).copy()
    y = xy[:, :, 1]
    assert np.all(y[:, 49:52] == -22), 'g must share the e and s overshoot'
    assert np.all(y[:, 73:76] == 1038)
    assert np.all(y[:, 50] - y[:, 25] >= 160), 'g tail clearance'
    assert np.allclose(xy[:, 102], xy[:, 150])
    xy[:, :, 0] -= y * np.tan(np.deg2rad(-font['post'].italicAngle))
    # Compare each corner with an ellipse through the same extrema.
    # Retain modest extra space towards the stem in small text.
    for pole in (102, 126):
        mid = (114 + pole) // 2
        centre = np.column_stack((xy[:, pole, 0], y[:, 114]))
        diagonal = (xy[:, mid] - centre) / (xy[:, 114] - xy[:, pole])
        radii = np.linalg.norm(diagonal, axis=1)
        assert np.all((radii > .99) & (radii < 1.10)), ('g counter', pole, radii.min(), radii.max())


def verify_superior_two(font):
    # The superscript has a separate drawing. Matching Unicode and sups
    # alone cannot catch swelling where the diagonal turns into the foot.
    def sample(points, start, end):
        t = np.linspace(0, 1, 33)[:, None]
        a = points[start]
        arc = []
        for b, c in decomposeQuadraticSegment(points[start+1:end+1].tolist()):
            b, c = np.asarray(b), np.asarray(c)
            arc.append((1-t)**2 * a + 2*t*(1-t) * b + t**2 * c)
            a = c
        return np.vstack(arc)

    glyph = font.getBestCmap()[0x00B2]
    for w in range(300, 901, 100):
        for size in (7.5, 12, 15):
            loc = dict(wght=w, opsz=size)
            g = font.getGlyphSet(location=loc)[glyph]._getGlyphInstance()
            points = np.asarray(g.coordinates, dtype=float)
            assert len(points) == 77 and all(g.flags[i] & 1 for i in (1, 10, 19, 65, 74))
            outer = np.vstack([sample(points, 1, 10), sample(points, 10, 19)])
            inner = sample(points, 65, 74)[::4]
            distance = inner[:, None, :] - outer[None, :, :]
            widths = np.sqrt(np.min(np.sum(distance**2, axis=2), axis=1))
            # Allow for italic shear and rounding on the production grid.
            assert np.ptp(widths) < 4, (glyph, loc, widths.min(), widths.max())


def verify(reference,folder,name):
    old=find(reference,name)
    new=find(folder,name)
    with TTFont(old) as f,TTFont(new) as g,TTFont(new.with_suffix('.woff2')) as web:
        parity(g,web)
        verify_superior_two(g)
        assert f['head'].unitsPerEm==8000 and g['head'].unitsPerEm==2000
        assert f.getGlyphOrder()==g.getGlyphOrder() and len(g.getGlyphOrder())==430
        assert f.getBestCmap()==g.getBestCmap() and len(g.getBestCmap())==377
        for table in ['cmap','name','GSUB','STAT','fvar','avar','meta','gasp']:
            assert f.reader[table]==g.reader[table],(table,name)
        for attr in ['fsType','fsSelection','usWeightClass','usWidthClass']:
            assert getattr(g['OS/2'],attr)==getattr(f['OS/2'],attr)
        for obj,fields in (('OS/2',('sTypoAscender','sTypoDescender','usWinAscent','usWinDescent','sxHeight','sCapHeight')),('hhea',('ascent','descent','lineGap'))):
            for attr in fields:
                assert abs(getattr(g[obj],attr)-getattr(f[obj],attr)/4)<=.5
        assert g['OS/2'].usWinAscent>=2352
        assert g['OS/2'].fsType==0 and g['OS/2'].achVendID=='LHUI'
        from release96 import OFL,HERE,VERSION
        for font in (g,web):
            assert font['name'].getDebugName(0)==(HERE.parent/'OFL.txt').read_text().splitlines()[0]
            assert font['name'].getDebugName(13)==OFL and font['name'].getDebugName(14)=='https://openfontlicense.org'
            for cp in (0x2028,0x2029):
                gl=font.getBestCmap()[cp]
                assert font['hmtx'][gl]==(0,0) and font['glyf'][gl].numberOfContours==0
        assert g['name'].getDebugName(5)=='Version '+VERSION
        assert abs(g['head'].fontRevision-float(VERSION)) < .00001
        assert g['name'].getDebugName(3)==VERSION+';LHUI;'+g['name'].getDebugName(6)
        small_g = g.getBestCmap()[ord('g')]
        small_w = g.getBestCmap()[ord('w')]
        arcs={f.getBestCmap()[ord(c)] for c in CORNERS}
        peaks={'regular grid':0,'fitted curves':0,'advance':0}
        count=checks=0
        for n in f.getGlyphOrder():
            a,b=f['glyf'][n],g['glyf'][n]
            assert a.numberOfContours==b.numberOfContours,n
            if a.isComposite():
                assert [c.glyphName for c in a.components]==[c.glyphName for c in b.components],n
                assert all(c.getComponentInfo()[1][:4]==d.getComponentInfo()[1][:4] for c,d in zip(a.components,b.components))
            elif a.numberOfContours:
                assert (a.endPtsOfContours,a.flags)==(b.endPtsOfContours,b.flags),n
            assert g['hmtx'][n][1]==getattr(b,'xMin',0)
            vs=g['gvar'].variations.get(n,[])
            row=data_row(g,'HVAR',g['HVAR'].table.AdvWidthMap.mapping[n])
            for v in vs:
                assert v.coordinates[-4]==(0,0)
                row[support_key(v.axes)]-=v.coordinates[-3][0]
            assert not any(row.values()),('inconsistent advances',n)
            supports=[key(v.axes) for v in [*vs,*f['gvar'].variations.get(n,[])]]
            axes=knots(supports)
            drawings = values(g,n,axes)
            if n == small_g:
                verify_g_bowl(g, drawings)
            if n == small_w:
                # The valleys and the two inner terminal tips must match
                # in height, allowing one unit of independent grid fitting.
                y = drawings[:, 1:-8:2]
                for i, j in ((3, 6), (2, 7)):
                    assert np.max(np.abs(y[:, i] - y[:, j])) <= 1.001, ('w', i, j)
            diff=np.abs(values(f,n,axes)/4-drawings)
            count+=len(diff)
            checks+=diff.size
            category='fitted curves' if n in arcs else 'regular grid'
            peak=float(np.max(diff))
            assert peak<=(1.551 if n in arcs else .76001),(n,peak)
            peaks[category]=max(peaks[category],peak)
            peaks['advance']=max(peaks['advance'],float(diff[:,-6].max()))
        print(new.name,len(g.getGlyphOrder()),'glyphs',count,'glyph locations',checks,
              'coordinate comparisons. Peak errors in 2k units',peaks,flush=True)

if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--reference',type=Path,default=Path(__file__).resolve().parent/'Licensed')
    ap.add_argument('--fonts',type=Path,default=Path('Fonts'))
    args=ap.parse_args()
    for name in ('TynecutGrotesk','TynecutGrotesk-Italic'):verify(args.reference,args.fonts,name)
