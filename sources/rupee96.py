"""Indian rupee sign. Bars follow the yen's mitre, bowl and leg follow the cap weight."""
from itertools import product
from math import radians, tan
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel
from core90 import Master,grid
from family90 import append_rows

def draw(m):
    # Use the pound sign's width. Narrow bars keep both openings clear at Black.
    pen=TTGlyphPen(None)
    width=round(m.width('£'))
    a=m.glyph('F').coordinates
    t=5600-a[3][1]
    slant=tan(radians(m.angle))
    bar=.71*t+66
    mid=.49*t+102
    left=390
    right=width-392
    cap=5600
    floor=2250-.17*(t-685)
    top=cap-bar
    middle=(floor+cap)*.5
    upper=middle+mid*.5
    lower=middle-mid*.5
    inner=floor+bar
    radius=width*.35
    x=width*.387
    outside=x+radius
    inside=outside-t*.92
    # Work in unslanted coordinates, then apply the italic around mid-height.
    def pt(a,b):return (round(a+m.lean*(b-2350)),round(b))
    def line(a,b):pen.lineTo(pt(a,b))
    def quad(a,b,c,d):pen.qCurveTo(pt(a,b),pt(c,d))
    def barend(y,h):
        line(right-h*slant,y)
        line(right,y-h)
    pen.moveTo(pt(left,cap))
    barend(cap,bar)
    start=outside-.29*radius
    line(start,top)
    quad(outside-.06*radius,top-.36*(top-upper),outside,upper)
    barend(upper,mid)
    line(outside,lower)
    # The bowl turns into a diagonal that follows the cap R leg.
    base=left+.83*t+240
    shoulder=base+(.12*t)
    quad(outside-.056*radius,lower-.56*(lower-floor),outside-.34*radius,lower-.80*(lower-floor))
    quad(outside-(.34+.284*5/6)*radius,floor,shoulder,floor)
    rightleg=width-410
    line(rightleg,0)
    line(rightleg-1.29*t,0)
    line(left+bar*.66*slant,floor+38)
    line(left,inner)
    line(x,inner)
    quad(inside-.06*(inside-x),inner,inside,lower)
    line(left+slant*mid,lower)
    line(left,upper)
    line(inside,upper)
    quad(inside-.06*(inside-x),top,x,top)
    line(left+slant*bar,top)
    pen.closePath()
    assert top-upper>300 and lower-inner>300 and inside>x and outside<right-mid*slant
    g=pen.glyph()
    g.recalcBounds(None)
    return g,width

def apply(f):
    cp=0x20b9
    name='uni20B9'
    assert cp not in f.getBestCmap()
    locs=list(product((400,300,500,700,900),(28,0,7,14,21),(16,10.5,7.5)))
    vm=VariationModel([grid(f,l) for l in locs],axisOrder=['wght','TCUT','opsz'])
    coords=[]
    for loc in locs:
        g,aw=draw(Master(f,*loc))
        if not coords:base=g;advance=aw
        assert g.flags==base.flags and g.endPtsOfContours==base.endPtsOfContours
        pts=g.coordinates.copy()
        pts.extend([(0,0),(aw,0),(0,0),(0,0)])
        coords.append(pts)
    def rounded(z):
        z.toInt()
        return z
    deltas=vm.getDeltas(coords,round=rounded)
    vs=[TupleVariation(s,list(d)) for s,d in zip(vm.supports[1:],deltas[1:]) if any(x or y for x,y in d)]
    f['glyf'][name]=base
    f.setGlyphOrder(list(f['glyf'].glyphOrder))
    f['maxp'].numGlyphs=len(f.getGlyphOrder())
    f['hmtx'][name]=(advance,base.xMin)
    f['gvar'].variations[name]=vs
    for t in f['cmap'].tables:
        if t.isUnicode():t.cmap[cp]=name
    row={tuple(sorted(v.axes.items())):v.coordinates[-3][0] for v in vs if v.coordinates[-3][0]}
    f['HVAR'].table.AdvWidthMap.mapping.update(append_rows(f,'HVAR',{name:row}))
    f['GDEF'].table.GlyphClassDef.classDefs[name]=1
