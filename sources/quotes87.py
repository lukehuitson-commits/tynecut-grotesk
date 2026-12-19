"""Optical comma-shaped quotation marks in Tynecut, including U+2019."""
from math import sin, cos, tan, radians
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import VariationModel
from fontTools.misc.roundTools import otRound
from verify79 import require

# Head radius, top, bottom, tail thickness at the terminal, in 8000/em.
# Bold and Black need the same optical feature as the lighter weights.
SIZES={
    300:(406,5760,3660,292),
    350:(440,5760,3616,320),
    400:(464,5760,3584,344),
    700:(556,5784,3480,416),
    900:(616,5792,3408,464),
}
QUOTES='‘’“”'
# Insert off-curve handles at the head only. At display sizes these
# coincide with existing corner points, preserving every straight edge.
REINDEX=[0,0,*range(1,35),35,35,35,0]
FLAGS=[1,0,1]+[0,1]*8+[1]+[0,1]*8+[0,1,0,0]
assert len(REINDEX)==len(FLAGS)==40

def cubic(start,c1,c2,end,n):
    """Fit n short quadratics through the cubic's ends and midpoints."""
    def point(t):
        u=1-t
        return tuple(a*u**3+3*b*u*u*t+3*c*u*t*t+d*t**3 for a,b,c,d in zip(start,c1,c2,end))
    out=[]
    for i in range(n):
        a=point(i/n)
        b=point((i+.5)/n)
        c=point((i+1)/n)
        out.extend([tuple(2*y-(x+z)/2 for x,y,z in zip(a,b,c)),c])
    return out

def hook(radius,depth,terminal):
    r=radius
    def pole(deg,scale=1):
        a=radians(deg)
        return (scale*r*cos(a),scale*r*sin(a))
    def ctrl(a,b):
        return pole((a+b)/2,1/cos(radians((a-b)/2)))
    # Clockwise. The outside curve leaves the head vertically, while the
    # inner curve returns under the bulb with a visible notch.
    path=[pole(45),ctrl(45,0),pole(0)]
    tip=(-.92*r,-depth)
    path+=cubic(path[-1],(r,-.55*depth),(.63*r,-.81*depth),tip,8)
    path.append((-1.24*r,-depth+terminal))
    neck=-72
    path+=cubic(path[-1],(-.35*r,-depth+terminal+.13*depth),
                (.29*r,-1.32*r),pole(neck),4)
    step=(-180-neck)/4
    for i in range(4):
        a=neck+i*step
        path.extend([ctrl(a,a+step),pole(a+step)])
    path.extend([ctrl(180,135),pole(135),ctrl(135,90),ctrl(90,45)])
    return path

def drawing(f,c,w,lean):
    # Use the actual sidebearings and pitch at the display master.
    # Existing optical translation tuples remain active independently.
    gs=f.getGlyphSet(location=dict(wght=w,TCUT=0,opsz=15))
    cmap=f.getBestCmap()
    single=gs[cmap[0x2019]].width
    pitch=gs[cmap[0x201D]].width-single
    count=2 if c in '“”' else 1
    direction=-1 if c in '‘“' else 1
    radius,top,bottom,terminal=SIZES[w]
    cy=top-radius if direction==1 else bottom+radius
    path=hook(radius,top-bottom-radius,terminal)
    result=[]
    for j in range(count):
        cx=single/2+pitch*j+direction*.095*radius+lean*(cy-2032)
        for k,(x,y) in enumerate(path):
            # Keep the head circular in italics. Let the tail follow
            # the slant with a gentle transition at the neck.
            fall=max(0, -y-.92*radius) if 3<=k<=27 else 0
            result.append((otRound(cx+direction*(x-.80*lean*fall)),otRound(cy+direction*y)))
    return GlyphCoordinates(result)

def apply(f):
    weights=list(SIZES)
    model=VariationModel([f.normalizeLocation(dict(wght=w,TCUT=28,opsz=15)) for w in weights],axisOrder=['wght'])
    lean=tan(radians(-f['post'].italicAngle))
    for c in QUOTES:
        name=f.getBestCmap()[ord(c)]
        g=f['glyf'][name]
        variations=f['gvar'].variations[name]
        count=g.numberOfContours
        require(count==(2 if c in '“”' else 1) and g.endPtsOfContours==[36*(j+1)-1 for j in range(count)],'quote topology',name)
        require(not g.program.getBytecode(),'unexpected quote instructions')
        targets=[drawing(f,c,w,lean) for w in weights]
        order=[j*36+i for j in range(count) for i in REINDEX]
        g.coordinates=GlyphCoordinates([g.coordinates[i] for i in order])
        g.flags=bytearray(FLAGS*count)
        g.endPtsOfContours=[(j+1)*40-1 for j in range(count)]
        for t in variations:
            require(None not in t.coordinates,'interpolated quote data',name)
            t.coordinates=[t.coordinates[i] for i in order]+t.coordinates[-4:]
        # Express the target-minus-display difference as discrete
        # variation terms. Preserve original widths, spacing and anchors.
        changes={}
        def accumulate(axes,coords):
            key=tuple(sorted(axes.items()))
            if key in changes:changes[key]+=coords
            else:changes[key]=coords
        accumulate({},-g.coordinates)
        for t in variations:
            if 'opsz' in t.axes:
                require(len(set(t.coordinates[:-4]))==1,'unrecognised spacing term')
                continue
            accumulate(t.axes,-GlyphCoordinates(t.coordinates[:-4]))
        for axes,delta in zip(model.supports,model.getDeltas(targets, round=lambda a:a)):
            accumulate(axes,delta)
        for key,coords in changes.items():
            coords.toInt()
            if not any(x or y for x,y in coords):continue
            for zone in ((-1,-1,-.6),(-1,-.6,0)):
                variations.append(TupleVariation(dict(key,opsz=zone),list(coords)+[(0,0)]*4))
