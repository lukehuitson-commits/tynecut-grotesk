"""Lowercase bowls in 1000/em coordinates. Shared construction for
the four heavy stem-and-bowl letters, with optical joins at the upright.
"""
from math import pi, cos, sin, tan, radians, sqrt
from functools import lru_cache
tails=(
 ('M276 -200.4 C440 -200.4 530.4 -122 530.4 23',
  'V23 C459.6 -86 398 -135 276 -135 C190 -135 136 -113 113 -76 H37 C57 -151 149 -200.4 276 -200.4'),
 ('M262 -215.2 C426 -215.2 517.2 -131 517.2 23',
  'V23 C416.8 -77 361 -123 262 -123 C188 -123 138 -103 119 -72 H19 C40 -151 132 -215.2 262 -215.2'),
 ('M248 -230 C410 -230 504 -139 504 23',
  'V23 C374 -68 326 -114 248 -114 C184 -114 141 -93 125 -65 H0 C13 -146 107 -230 248 -230'),
 ('M248 -244.8 C416 -244.8 518.8 -145 518.8 23',
  'V23 C359.2 -63 319 -99.2 248 -99.2 C187 -99.2 148 -76 133.6 -50.2 H-17.4 C-.6 -152 101 -244.8 248 -244.8')
)
group=('b','p','d','q','g')
def widen(c,w):
    # Additional reach in 1000/em units. Compensate horizontally for the
    # shared x-height while retaining the width of each stem.
    if w>400:
        if c in ('p','d','b','q'):return 4 if w==600 else -24
        return 0
    i=w//200-1
    if c in ('g','o'):return (56,28)[i]
    if c in group:return (54,26)[i]
    return {'c':(52,26),'e':(52,26),'a':(46,23),'s':(40,20)}.get(c,(0,0))[i]

def heavy_bowl(c,w):
    """One pair of concentric ellipses. Reflect the outside stroke, reverse
    the stem and move only the two contacts with the upright as needed."""
    black=w==800
    t=159.6 if black else 130.
    left=65-t/2
    cx=(504+widen(c,w))/2
    cy=254.
    rx,ry=cx-left,265.
    ix,iy=(108.,118.) if black else (122.,145.125)
    k=4/3*tan(pi/8)
    # Work with the free quadrant on the positive x side.
    sign=1 if c in ('p','b') else -1
    reach=rx-t
    def pt(x,y):
        return f'{cx+sign*x:.7f} {cy+y:.7f}'
    def curve(a,b,p):
        return 'C'+pt(*a)+' '+pt(*b)+' '+pt(*p)
    def turn(a,b):
        return (curve((k*a,-b),(a,-k*b),(a,0))+
                curve((a,k*b),(k*a,b),(0,b)))
    counter=('M'+pt(0,-iy)+turn(ix,iy)+
             curve((-k*ix,iy),(-ix,k*iy),(-ix,0))+
             curve((-ix,-k*iy),(-k*ix,-iy),(0,-iy))+'Z')
    # Compare the shared shoulder with a true ellipse at the stem.
    # A local endpoint adjustment keeps the top notch small and open.
    radius=1.5*(k*rx)**2/((1-k)*ry)
    # Reflect the same shoulder across the midline. Only the cut face
    # changes direction, so the bowl and counter stay fixed on both axes.
    depth=30.
    drop=depth*.304
    x1=sqrt(2*radius*drop/3)
    x2=reach*2/3
    top=curve((-x1,ry),(-x2,ry-drop),(-reach,ry-depth))
    bottom=curve((-x2,-ry+drop),(-x1,-ry),(0,-ry))
    edge,stem=cx-sign*rx,cx-sign*reach
    y0=cy-ry+depth
    side=turn(rx,ry)
    if c in ('b','d'):
        outer=('M'+pt(0,-ry)+side+top+
               f'V747 H{edge} V0 H{stem} V{y0:.7f}'+bottom)
    else:
        outer=(f'M{edge} -211 H{stem} V{y0:.7f}'+
               bottom+side+top+f'V508 H{edge}')
    return outer,counter

@lru_cache(None)
def bowl(c,w,angle=28):
    if w>=600 and c in ('p','d','b','q'):
        return heavy_bowl(c,w)
    i=w//200-1
    t=(70.8,100.4,130.,159.6)[i]
    inset=65-t/2
    cx=252+widen(c,w)/2
    cy=265.5 if c=='g' else 254
    rx=cx-inset
    ry=253.5 if c=='g' else 265
    ix=rx-t
    # Hold the horizontal strokes where they were. The wider Light and
    # Regular counters use their original flare at the stem.
    iy=(199.444,171.122,145.18,127.568)[i]
    if c=='g':
        # Shorter bowl above the returning descender.
        iy=(188.7,162.2,134.5,118.2)[i]
    mirrored=c in ('b','p')
    direction=-1 if mirrored else 1
    stem=cx+direction*ix
    edge=cx+direction*rx
    cap=508
    # Give g the same short vertical contact as q. Place the cut
    # independently, so the bowl stays still as the angle changes.
    depth=(77,79,81,87)[i]
    y1=cy+ry-(30 if c=='g' and w>=600 else depth)
    y0=cy-ry+depth
    bias=(3,9,19,25)[i]
    pole=cx-direction*bias
    k=4/3*tan(pi/8)
    # Both sides of each pole share a tangent and a radius of curvature.
    # Keep the outside quadrant full, then turn more sharply into the join.
    arm=(k*rx-.58*bias)*(1,.97,.90,.87)[i]
    radius=1.5*arm**2/((1-k)*ry)
    def xy(p):
        return f'{p.real:.6f} {p.imag:.6f}'
    def cubic(p0,p1,p2,p3,reverse=False):
        pts=(p2,p1,p0) if reverse else (p1,p2,p3)
        return 'C'+' '.join(map(xy,pts))
    def shoulder(sign,reverse=False):
        p=complex(pole,cy+sign*ry)
        e=complex(stem,y1 if sign>0 else y0)
        drop=.20*abs(p.imag-e.imag)
        a=p+direction*sqrt(2*radius*drop/3)
        b=p+.685*(e.real-pole)-1j*sign*drop
        return cubic(p,a,b,e,reverse)
    def flank(sign,reverse=False):
        p=complex(pole,cy+sign*ry)
        e=complex(cx-direction*rx,cy)
        return cubic(p,p-direction*arm,e+1j*sign*k*ry,e,reverse)
    def inner(start,end):
        def point(theta):return complex(cx+ix*cos(theta),cy+iy*sin(theta))
        def tangent(theta):return complex(-ix*sin(theta),iy*cos(theta))
        u,v=point(start),point(end)
        # Slightly fuller counter beside the upright.
        flare=.132 if cos((start+end)/2)*direction>0 else 0
        m=1+flare*(1.2 if abs(cos(start))>.5 else .52)
        n=1+flare*(1.2 if abs(cos(end))>.5 else .52)
        return cubic(u,u+m*k*tangent(start),v-n*k*tangent(end),v)
    q=pi/2
    counter=f'M{cx} {cy-iy:.6f}'+''.join(inner(j*q,(j+1)*q) for j in (-1,0,1,2))+'Z'
    bottom=shoulder(-1,True)
    side=flank(-1)+flank(1,True)
    top=shoulder(1)
    if c=='g':
        # Align the bottom of the descender and keep its thickness.
        import re
        def tail(s):
            def align(m):
                y=float(m.group())
                return str(y-inset*min(1,-y/80))
            return re.sub(r'(?<= )-[0-9]+(?:[.][0-9]+)?',align,s)
        outer=tail(tails[i][0])+f'V{cap} H{stem} V{y1:.6f}'+shoulder(1,True)+flank(1)+flank(-1,True)+shoulder(-1)+tail(tails[i][1])
    elif c in ('b','d'):
        outer=f'M{pole} {cy-ry:.6f}'+side+top+f'V747 H{edge} V0 H{stem} V{y0:.6f}'+bottom
    elif c in ('p','q'):
        outer=f'M{edge} -211 H{stem} V{y0:.6f}'+bottom+side+top+f'V{cap} H{edge}'
    return outer,counter

# Fraction of the additional width at each anchor. Both edges of a stem
# or a cut move together. Curve handles follow their local arc, keeping
# the pole tangents and the original form of the diagonal waist.
reach={
    'o':((.5,1,.5,0),(.5,1,.5,0)),
    'c':((.5,1,1,.5,0,.5,1,1,.5,0),),
    'e':((.5,1,1,.5,0,1,1,.5,0),(0,.5,1)),
    'a':((.38,1,1,1,1,.5,0,0,.5,1,1,.40,0),(.38,0,.41,1,1)),
    's':((.5,1,.53,0,.5,1,1,.5,0,.47,1,.5,0,0),)
}

def open_arcs(c,j,edges,w):
    dw=widen(c,w)
    placements=reach[c][j]
    assert len(placements)==len(edges)
    for n,(p,q,ctrl) in enumerate(edges):
        a=dw*placements[n]
        b=dw*placements[(n+1)%len(edges)]
        def move(x,y):
            f=(x-p.real)/(q-p).real if p.real!=q.real else 0
            return (x+a+f*(b-a),y)
        edges[n]=[p+a,q+b,tuple(move(*pt) for pt in ctrl)]
