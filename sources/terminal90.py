"""Sharpen the inner e terminal while pinning both ends of its horizontal cut."""
from itertools import product
from math import radians,tan
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.models import VariationModel
from core90 import grid, Master

# Index of the inside corner. Accented e forms reference e as a component.
CORNERS={'e':62,'æ':125,'œ':86}
BLACK_ANGLE=50

def correction(m,c):
    j=CORNERS[c]
    g=m.glyph(c)
    if m.w != 900:
        return GlyphCoordinates([(0,0)]*(len(g.coordinates)+4))
    p=g.coordinates
    assert p[j][1]==p[j+1][1] and p[j][0]<p[j+1][0]
    angle=BLACK_ANGLE-(3 if m.lean else 0)+(2 if m.opsz<15 else 0)
    x,y=p[j]
    hx,hy=p[j-1]
    # Advance the quadratic handles in proportion to t²(1−t). This has
    # zero displacement at each endpoint and zero slope at the floor.
    shift=round(x-hx-(y-hy)/tan(radians(angle)))
    d=GlyphCoordinates([(0,0)]*(len(p)+4))
    if shift<=0:return d
    def bump(t):return t*t*(1-t)
    for i in range(1,12,2):
        k=j-12+i
        d[k]=round(shift*bump(i/12)/bump(11/12)),0
    # Keep all five internal tangents continuous across the curve.
    for k in range(j-10,j,2):
        d[k]=tuple(round((p[k-1][a]+d[k-1][a]+p[k+1][a]+d[k+1][a])/2-p[k][a]) for a in range(2))
    return d

def apply(f):
    # The 700 knot confines the correction to the last interval of wght.
    locs=list(product((350,700,900),(28,),(15,7.5)))
    vm=VariationModel([grid(f,l) for l in locs],axisOrder=['wght','opsz'])
    sources=[Master(f,*l) for l in locs]
    for c in CORNERS:
        n=f.getBestCmap()[ord(c)]
        base=f['glyf'][n]
        deltas=vm.getDeltas([correction(m,c) for m in sources])
        base.coordinates+=GlyphCoordinates(deltas[0][:-4])
        base.recalcBounds(f['glyf'])
        for support,delta in zip(vm.supports[1:],deltas[1:]):
            delta.toInt()
            if any(x or y for x,y in delta):
                f['gvar'].variations[n].append(TupleVariation(support,list(delta)))
