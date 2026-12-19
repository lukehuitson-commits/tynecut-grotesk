"""Ten paired Latin letterforms, derived at the same weights as the alphabet."""
from copy import deepcopy
from functools import lru_cache
from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel, normalizeLocation
import ae68,oe68,sharps68,strokes68

# On the left, Æ has A's diagonal, but it presents E's arms on the right.
# Each pair of reference letters names the exposed left and right sides.
SIDES={'Æ':'AE','æ':'ae','Œ':'OE','œ':'oe','Ø':'OO','ø':'oo','Ł':'LL','ł':'ll','ß':'hb','ẞ':'HB'}
def module(c):
    if c in 'Ææ':return ae68
    if c in 'Œœ':return oe68
    if c in 'ØøŁł':return strokes68
    return sharps68

AXES=dict(wght=(300,400,900),TCUT=(0,28,28),opsz=(7.5,15,15))
GRID=[(w,a,px) for w in (400,300,700,900) for a in (28,0,14,21,24) for px in (20,10,13,16)]
model=VariationModel([normalizeLocation(dict(wght=w,TCUT=a,opsz=px*.75),AXES)
                      for w,a,px in GRID],axisOrder=list(AXES))
def build(f):
    outlines={c:[] for c in SIDES}
    base={}
    for w,a,px in GRID:
        gs=f.getGlyphSet(location=dict(wght=w,TCUT=a,opsz=px*.75))
        @lru_cache(None)
        def parent(c):
            g=gs[f.getBestCmap()[ord(c)]]
            gl=g._getGlyphInstance()
            gl.coordinates.toInt()
            gl.recalcBounds(None)
            return gl,otRound(g.width)
        def get(c):
            gl,adv=parent(c)
            return deepcopy(gl),adv
        for c in SIDES:
            g,adv=module(c).draw(c,w,a,px,get)
            adv=otRound(adv);g.coordinates.toInt();g.recalcBounds(None)
            assert adv>0 and g.numberOfContours>0,(c,w,a,px)
            first=base.setdefault(c,(g,adv))[0]
            assert first.flags==g.flags and first.endPtsOfContours==g.endPtsOfContours,(c,w,a,px)
            outlines[c].append(GlyphCoordinates([*g.coordinates,(0,0),(adv,0),(0,0),(0,0)]))
    def rounded(coords):
        return GlyphCoordinates([(otRound(x),otRound(y)) for x,y in coords])
    results={}
    for c,coords in outlines.items():
        variations=[];widths=[]
        g,adv=base[c]
        for axes,pts in zip(model.supports,model.getDeltas(coords,round=rounded)):
            if axes and any(x or y for x,y in pts):
                variations.append(TupleVariation(axes,list(pts)))
                if pts[-3][0]:widths.append((axes,pts[-3][0]))
        results[c]=(g,(adv,g.xMin),variations,widths)
    return results

# The historical comparison faces show earlier versions of other letters.
# Keep these ten drawings fixed within an edition across the comparisons.
_masters={}
def add(f,register,inherit,letters):
    family=f['name'].getDebugName(1)
    if family not in _masters:_masters[family]=build(f)
    for c,values in _masters[family].items():
        name='uni%04X'%ord(c)
        register(c,name,*deepcopy(values))
        letters[name]=c
        inherit[name]=tuple(f.getBestCmap()[ord(k)] for k in SIDES[c])
