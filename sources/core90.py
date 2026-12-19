"""Tynecut Grotesk. Native variable outlines for the remaining Latin Core characters."""
from functools import lru_cache
from itertools import product
from math import radians, tan
from copy import deepcopy
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.roundTools import otRound
from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel

WEIGHTS=(350,300,500,700,900)
ANGLES=(28,0,3,6,9,12,15,18,21,24,26)
SIZES=(15,7.5,8.25,9,10.5,12,13.5)

class Master:
    """Read the completed typeface at one user-space location, including avar."""
    def __init__(self,f,w=350,angle=28,opsz=15):
        self.f=f
        self.w,self.angle,self.opsz=w,angle,opsz
        self.lean=tan(radians(-f['post'].italicAngle))
        self.cmap=f.getBestCmap()
        self.gs=f.getGlyphSet(location=dict(wght=w,TCUT=angle,opsz=opsz))
        self.cache={}
    def glyph(self,c):
        if c not in self.cache:
            g=self.gs[self.cmap[ord(c)]]._getGlyphInstance()
            g.recalcBounds(self.f['glyf'])
            self.cache[c]=g
        return self.cache[c]
    def width(self,c):
        return self.gs[self.cmap[ord(c)]].width
    def copy(self,pen,c,xx=1,xy=0,yx=0,yy=1,dx=0,dy=0):
        self.glyph(c).draw(TransformPen(pen,(xx,xy,yx,yy,dx,dy)),self.f['glyf'])

def outline(mod,c,m):
    pen=TTGlyphPen(None)
    width=otRound(mod.draw(c,m,pen))
    g=pen.glyph()
    g.recalcBounds(None)
    if not (g.numberOfContours>0 and width>0 and g.xMax>g.xMin and g.yMax>g.yMin):
        raise ValueError(('empty glyph',c,m.w,m.angle,m.opsz))
    return g,width

def grid(f,loc):
    # Work on exact F2Dot14 breakpoints to match the original gvar tables.
    w,a,o=loc
    return {k:floatToFixedToFloat(v,14) for k,v in f.normalizeLocation(dict(wght=w,TCUT=a,opsz=o)).items() if v}

def build(f,modules,append_rows,full=True):
    @lru_cache(None)
    def master(loc):
        return Master(f,*loc)
    @lru_cache(None)
    def model(angular,optical):
        angles=ANGLES if angular else (28,)
        sizes=SIZES if optical else (15,)
        if not full:
            if angular:angles=(28,0)
            if optical:sizes=(15,7.5)
        locs=list(product(WEIGHTS,angles,sizes))
        return locs,VariationModel([grid(f,l) for l in locs],axisOrder=['wght','TCUT','opsz'])
    extra={}
    for mod in modules:
        for c in mod.CHARS:
            angular=c in getattr(mod,'ANGULAR','ÐðÞþĐđĦħ¢¥×÷−¡¿«»‹›‚„¶§™ª')
            optical=c not in '¨¯´¸ˆˇ˘˙˚˛˜˝'
            locs,vm=model(angular,optical)
            name='uni%04X'%ord(c)
            assert name not in f['hmtx'].metrics and ord(c) not in f.getBestCmap() and name not in extra
            coords=[]
            for j,loc in enumerate(locs):
                g,width=outline(mod,c,master(loc))
                if not j:
                    base=g
                    advance=width
                elif (g.endPtsOfContours,g.flags)!=(base.endPtsOfContours,base.flags):
                    raise ValueError(('incompatible masters',c,loc,base.endPtsOfContours,g.endPtsOfContours))
                pts=g.coordinates.copy()
                pts.extend([(0,0),(width,0),(0,0),(0,0)])
                coords.append(pts)
            # Quantise each delta before predicting the next master. This
            # prevents cumulative rounding in the short, angled terminals.
            def quantise(values):
                values.toInt()
                return values
            terms=vm.getDeltas(coords,round=quantise)
            changes=[];widths={}
            for support,d in zip(vm.supports[1:],terms[1:]):
                if not any(x or y for x,y in d):continue
                changes.append(TupleVariation(support,list(d)))
                if d[-3][0]:widths[tuple(sorted(support.items()))]=d[-3][0]
            extra[name]=(c,base,advance,changes,widths)
    master.cache_clear()
    glyf=f['glyf']
    for n,(c,g,w,delta,row) in extra.items():
        glyf[n]=g
        f['hmtx'][n]=(w,g.xMin)
        f['gvar'].variations[n]=delta
    f.setGlyphOrder(list(glyf.glyphOrder))
    f['maxp'].numGlyphs=len(glyf.glyphOrder)
    for st in f['cmap'].tables:
        if st.isUnicode():st.cmap.update({ord(row[0]):name for name,row in extra.items()})
    widths=append_rows(f,'HVAR',{n:v[4] for n,v in extra.items()})
    f['HVAR'].table.AdvWidthMap.mapping.update(widths)
    f['OS/2'].recalcUnicodeRanges(f)
    return extra
