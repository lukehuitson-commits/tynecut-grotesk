"""Refine the right shoulder of e independently of its lower terminal."""
from itertools import product
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from core90 import Master, WEIGHTS, grid

SIDES={'e':36,'æ':99,'œ':60}
SIZES=(15,13.5,12,10.5,9.75,9,8.25,7.5)

def edited(j):
    # Include the approach to the crown, skipping the on-curve apex.
    return (j-13,*range(j-11,j))

def offsets(m,c):
    j=SIDES[c]
    raw=m.glyph(c).coordinates
    p=raw.copy()
    p.toInt()
    a=j-12
    x,y=p[j]
    top=p[a][1]
    # Continue the short straight edge back through the join. The upright
    # is exactly vertical. In italic follow the actual local edge angle.
    slope=(raw[j][0]-raw[j+1][0])/(raw[j][1]-raw[j+1][1])
    aim=p[j-1][1]-y+12
    aim-=(y+aim-top)%2
    def cost(h):
        return abs(h*slope-round(h*slope))+.035*abs(h-aim)
    reach=min(range(aim-4,aim+5,2),key=cost)
    tip=(x+round(reach*slope),y+reach)
    # Distribute the change in the two endpoint handles along all six
    # quadratics. The cubic basis keeps the overshoot and both anchors.
    def move(t):return t*t*(1-t)/((11/12)**2/12)
    def snap(v,reference):return reference+2*round((v-reference)/2)
    q=p.copy()
    q[a-1]=(p[a-1][0],top)
    for i in range(1,12,2):
        u,v=p[a+i]
        up=(reach+y-p[j-1][1])*move(i/12)
        q[a+i]=(snap(u-7*move(1-i/12)+slope*up,tip[0]),snap(v+up,top))
    q[a+1]=(q[a+1][0],top)
    q[j-1]=tip
    # Equal parity on neighbouring controls makes each intervening
    # on-curve knot their exact midpoint on the integer TrueType grid.
    for k in range(a+2,j,2):
        q[k]=tuple((l+r)//2 for l,r in zip(q[k-1],q[k+1]))
    # Express x relative to the edge and y relative to the baseline.
    # Thus every upright incoming handle has x=0 even between masters.
    row=GlyphCoordinates([(0,0)]*(len(p)+4))
    for k in edited(j):row[k]=(q[k][0]-x,q[k][1])
    return row

def tents(f,tag,values):
    positions={v:grid(f,(v,28,15) if tag=='wght' else (350,28,v)).get(tag,0) for v in values}
    knots=sorted(positions.values())
    for v in values[1:]:
        k=knots.index(positions[v])
        yield v,(knots[max(k-1,0)],knots[k],knots[min(k+1,len(knots)-1)])

def apply(f):
    # Use local supports so the grid-aligned handles stay aligned between
    # the source weight knots. Only the italic needs optical compensation.
    sizes=SIZES if f['post'].italicAngle else (15,)
    locations={(w,o):Master(f,w,28,o) for w,o in product(WEIGHTS,sizes)}
    for c in SIDES:
        n=f.getBestCmap()[ord(c)]
        g=f['glyf'][n]
        d={key:offsets(m,c) for key,m in locations.items()}
        def add(region,delta):
            if any(x or y for x,y in delta):
                f['gvar'].variations[n].append(TupleVariation(region,list(delta)))
        default=d[350,15]
        j=SIDES[c]
        for k in edited(j):
            g.coordinates[k]=(g.coordinates[j][0]+default[k][0],default[k][1])
        # Retain the existing x translation in each variation. Replace
        # only the twelve shoulder points, leaving both anchors pinned.
        for var in f['gvar'].variations[n]:
            for k in edited(j):var.coordinates[k]=(var.coordinates[j][0],0)
        g.recalcBounds(f['glyf'])
        for w,aw in tents(f,'wght',WEIGHTS):
            add({'wght':aw},d[w,15]-default)
            for o,ao in tents(f,'opsz',sizes):
                add({'wght':aw,'opsz':ao},d[w,o]-d[w,15]-d[350,o]+default)
        for o,ao in tents(f,'opsz',sizes):
            add({'opsz':ao},d[350,o]-default)
