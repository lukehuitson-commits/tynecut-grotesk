"""The inner arcs of Black a and e, shared with æ and œ in both families."""
from math import cos,sin,atan
from fontTools.ttLib.tables.TupleVariation import TupleVariation
def instance(f,c,w=900,px=20,a=28):
    gs=f.getGlyphSet(location={'wght':w,'TCUT':a,'opsz':px*.75})
    return gs[f.getBestCmap()[ord(c)]]._getGlyphInstance()
def arc(half,rise):
    # Tangency intersections for 12 even-angle quadratic pieces.
    # Pair even handles so that each joins its neighbour at an exact midpoint.
    radius=(half**2+rise**2)/(2*rise)
    step=2*atan(rise/half)/6
    controls=[]
    for j in range(6):
        t=step*(5.5-j)
        x=radius*sin(t)/cos(step/2);y=rise+radius*(cos(t)/cos(step/2)-1)
        controls.append((2*round(x/2),2*round(y/2)))
    controls+= [(-x,y) for x,y in controls[::-1]]
    curve=[(half,0)]
    for j,p in enumerate(controls):
        curve.append(p)
        if j!=11:curve.append(tuple((s+t)//2 for s,t in zip(p,controls[j+1])))
    curve.append((-half,0))
    assert curve[12]==(0,rise)
    return curve
def spline(z,i,p,q,r):
    # Approximate the cubic with six quadratics, projecting shared knots
    # onto the exact midpoints of the control handles.
    a=complex(*z[i])
    def at(t):
        return (1-t)**3*a+3*t*(1-t)**2*complex(*p)+3*(1-t)*t*t*complex(*q)+t**3*complex(*r)
    for j in range(6):
        pt=2*at((j+.5)/6)-(at(j/6)+at((j+1)/6))/2
        z[i+1+2*j]=(2*round(pt.real/2),2*round(pt.imag/2))
    z[i+12]=r
def mid(z,i,j):
    for k in range(i+2,j,2):z[k]=tuple(round((a+b)/2) for a,b in zip(z[k-1],z[k+1]))

def draw_a(z):
    # Preserve the original entry, apex and terminal positions. Ease the
    # descent on the left while keeping a vertical tangent at the stem.
    # Anchor to the apex so that the wider spacing proof retains its bearing.
    x,y=z[38]
    assert y==3130 and z[26]==(x+624,2714) and z[50]==(x-664,2839)
    spline(z,26,(x+624,2946),(x+344,y),z[38])
    spline(z,38,(x-308,y),(x-576,2980),z[50])
    z[27]=(x+624,z[27][1])
    z[37]=(z[37][0],3130)
    z[39]=(z[39][0],3130)
    mid(z,26,38)
    mid(z,38,50)

def draw_e(z,c):
    i=76 if c=='e' else len(z)-25
    left,bottom=z[i]
    right,_=z[i+1]
    x,top=z[i+13]
    assert (right-x,x-left,top-bottom)==(792,792,576)
    shape=arc(right-x,top-bottom)
    for n,(dx,dy) in enumerate(shape[1:-1],i+2):
        z[n]=(x+dx,bottom+dy)

def apply(f):
    for c in 'aæeœ':
        name=f.getBestCmap()[ord(c)]
        pts=instance(f,c).coordinates
        drawn=pts.copy()
        if c in 'aæ':
            draw_a(drawn)
        if c in 'eæœ':
            draw_e(drawn,c)
        delta=list(drawn-pts)+[(0,0)]*4
        # Full effect at Black display. Fade towards Bold and small text.
        vv=f['gvar'].variations[name]
        for sign in (1,-1):
            support={'wght':(.6,1.,1.)}
            if sign==-1:support['opsz']=(-1.,-1.,0.)
            change=[(int(sign*dx),int(sign*dy)) for dx,dy in delta]
            vv.append(TupleVariation(support,change))
