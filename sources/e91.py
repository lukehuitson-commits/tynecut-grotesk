"""Raise the lower cut of e, æ and œ to the height of the lower cut of s."""
from itertools import product
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from core90 import Master,WEIGHTS
from terminal90 import CORNERS
from shoulder90 import SIZES, tents
from e91data import MOVES

def apply(f):
    italic=bool(f['post'].italicAngle)
    # Both terminal heights vary only with weight. The lower arcs also
    # vary at the small optical master. Mitres leave both cuts unchanged.
    heights={}
    for w,o in product(WEIGHTS,SIZES):
        m=Master(f,w,28,o)
        s=m.glyph('s').coordinates
        assert s[12][1]==s[13][1]
        for c,j in CORNERS.items():
            p=m.glyph(c).coordinates
            assert p[j][1]==p[j+1][1]
            heights[c,w,o]=round(s[12][1]-p[j][1])
    # Match the original outline knots, including the stored F2Dot14
    # breakpoint at Medium. Leave all other variation data alone.
    warp=f['avar'].segments['wght']
    points={350:0.,300:-1.,500:warp[min(warp,key=lambda a:abs(a-150/550))],
            700:warp[min(warp,key=lambda a:abs(a-350/550))],900:1.}
    knots=sorted(points.values())
    for c,j in CORNERS.items():
        name=f.getBestCmap()[ord(c)]
        g=f['glyf'][name]
        assert g.flags[j]&g.flags[j+1]&1 and not g.flags[j-1]&1
        original={}
        if c in 'æœ':
            for w,o in product(WEIGHTS,(15,12,9.75,7.5)):
                pts=Master(f,w,28,o).glyph(c).coordinates
                original[w,o]=[tuple(round(v) for v in a) for a in pts[j-12:j]]
        def shift(w,o):
            row=GlyphCoordinates([(0,0)]*(len(g.coordinates)+4))
            moves=MOVES[italic,w,o,c]
            assert moves[12]==moves[13]==moves[11]
            assert all(heights[c,w,size]==moves[12][1] for size in SIZES)
            assert moves[0]==moves[-1]==(0,0)
            for i,value in enumerate(moves):row[j-12+i]=value
            return row
        d={(w,o):shift(w,o) for w,o in product(WEIGHTS,(15,7.5))}
        def add(region,delta):
            if any(x or y for x,y in delta):
                f['gvar'].variations[name].append(TupleVariation(region,list(delta)))
        base=d[350,15]
        g.coordinates+=GlyphCoordinates(base[:-4])
        small={'opsz':(-1.,-1.,0.)}
        add(small,d[350,7.5]-base)
        for w in WEIGHTS[1:]:
            i=knots.index(points[w])
            weight={'wght':(knots[max(0,i-1)],points[w],knots[min(len(knots)-1,i+1)])}
            add(weight,d[w,15]-base)
            add({**weight,**small},d[w,7.5]-d[w,15]-d[350,7.5]+base)
        # The joined letters have two extra interior optical knots. Store
        # the first five inner handles relative to the last one so its
        # exact tangent survives non-integer optical interpolation.
        if c in 'æœ':
            sizes=(15,12,9.75,7.5)
            def relative(w,o):
                # Read the source at the intermediate knots without
                # adding the endpoint lift twice.
                p=original[w,o]
                row=GlyphCoordinates([(0,0)]*(len(g.coordinates)+4))
                changes=MOVES[italic,w,o,c]
                for k in range(1,11):
                    row[j-12+k]=tuple(p[k][i]+changes[k][i]-p[11][i]-changes[11][i] for i in (0,1))
                return row
            d={(w,o):relative(w,o) for w,o in product(WEIGHTS,sizes)}
            base=d[350,15]
            for i in range(j-11,j-1):
                g.coordinates[i]=g.coordinates[j-1]
                for t in f['gvar'].variations[name]:
                    t.coordinates[i]=t.coordinates[j-1]
            g.coordinates+=GlyphCoordinates(base[:-4])
            for o,ao in tents(f,'opsz',sizes):
                add({'opsz':ao},d[350,o]-base)
            for w in WEIGHTS[1:]:
                i=knots.index(points[w])
                weight={'wght':(knots[max(0,i-1)],points[w],knots[min(len(knots)-1,i+1)])}
                add(weight,d[w,15]-base)
                for o,ao in tents(f,'opsz',sizes):
                    add({**weight,'opsz':ao},d[w,o]-d[w,15]-d[350,o]+base)
        g.recalcBounds(f['glyf'])
