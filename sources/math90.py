"""Currency signs and arithmetic operators, drawn in Tynecut's 8000-unit em."""
from math import sqrt

CHARS='¢¥×÷−'


def _outline(pen, pts, flags=None):
    pen.moveTo(pts[0])
    i=1
    while i<len(pts):
        if flags is None or flags[i]&1:
            pen.lineTo(pts[i])
            i+=1
        else:
            pen.qCurveTo(pts[i],pts[i+1])
            i+=2
    pen.closePath()


def _mix(a,b,t):
    return (a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))


def _at_y(a,b,y):
    return _mix(a,b,(y-a[1])/(b[1]-a[1]))


def _trim(pts,origin,shift,lean,first):
    # Intersect the oblique stem edge with the outside quadratic and
    # retain the handle for the segment that stays on the contour.
    a,b,c=pts
    def f(p):return p[0]-origin[0]-shift-lean*(p[1]-origin[1])
    sign=1 if f(a)>0 else -1
    assert f(c)*sign<0
    l,h=0.,1.
    for _ in range(36):
        t=(l+h)*.5
        u,v=_mix(a,b,t),_mix(b,c,t)
        p=_mix(u,v,t)
        if f(p)*sign>0:l=t
        else:h=t
    return (u,p) if first else (p,v)


def _cent(m,pen):
    # Match the interrupted vertical of the dollar, retaining the c's
    # entire inside contour. The projecting tips share the dollar's mitre.
    g=m.glyph('c')
    p=list(g.coordinates)
    s=m.glyph('$').coordinates
    top,bottom=p[24],p[0]
    rise=s[57][1]-s[56][1]
    half=.5*(s[57][0]-s[56][0]-m.lean*rise)
    def tip(origin,shift,y):
        return (origin[0]+shift+m.lean*(y-origin[1]),y)
    b0,b1=_trim(p[0:3],bottom,-half,m.lean,False)
    a0,a1=_trim(p[22:25],top,-half,m.lean,True)
    a2,a3=_trim(p[24:27],top,half,m.lean,False)
    b2,b3=_trim(p[96:99],bottom,half,m.lean,True)
    pts=[b0,b1]+p[2:23]+[a0,a1,tip(top,-half,5056-rise),tip(top,half,5056),a2,a3]+p[26:97]+[b2,b3,tip(bottom,half,-992+rise),tip(bottom,-half,-992)]
    flags=[1,0]+list(g.flags[2:23])+[0,1,1,1,1,0]+list(g.flags[26:97])+[0,1,1,1]
    # Centre the bowl at cap half height with equal projections above
    # and below. Compensate the sheared bowl for its new baseline.
    dy=768
    _outline(pen,[(x+96+dy*m.lean*.8,y+dy) for x,y in pts],flags)
    return m.width('c')+192


def _yen(m,pen):
    # Keep the full fork and base of Y. Trim the outside diagonals
    # into the upper crossbar to make a single continuous outline.
    y=m.glyph('Y').coordinates
    euro=m.glyph('€').coordinates
    bar=euro[2][1]-euro[1][1]
    gap=euro[1][1]-euro[45][1]
    cut=(euro[1][0]-euro[2][0]+m.lean*bar)/2
    # Reserve visible stem below the lower bar in Black at 28°.
    high=2016
    low=high-gap-bar
    half=(euro[41][0]-euro[2][0])*.44
    def tip(side,bottom,up):
        h=bottom+up*bar
        centre=(_at_y(y[0],y[1],h)[0]+_at_y(y[8],y[7],h)[0])/2
        return (centre+side*half+(1-2*up)*cut,h)
    pts=[y[0],_at_y(y[0],y[1],low),tip(-1,low,0),tip(-1,low,1),
         _at_y(y[0],y[1],low+bar),_at_y(y[0],y[1],high),tip(-1,high,0),
         tip(-1,high,1),_at_y(y[1],y[2],high+bar),*y[2:7],
         _at_y(y[7],y[6],high+bar),tip(1,high,1),tip(1,high,0),
         _at_y(y[8],y[7],high),_at_y(y[8],y[7],low+bar),
         tip(1,low,1),tip(1,low,0),_at_y(y[8],y[7],low),y[8]]
    _outline(pen,pts)
    return m.width('Y')


def _math(c,m,pen):
    p=m.glyph('+').coordinates
    # Copy the four actual outer endpoints, including shear and mitre.
    bar=[p[i] for i in (2,3,8,9)]
    cx=sum(x for x,y in bar)/4
    cy=sum(y for x,y in bar)/4
    t=p[3][1]-p[2][1]
    if c=='×':
        # Extend diagonals slightly for optical parity with the plus.
        length=(p[8][0]+p[9][0]-p[2][0]-p[3][0])/2
        h=length*.545/sqrt(2)
        d=t*.49/sqrt(2)
        a,b=h+d,h-d
        pts=[(0,-2*d),(-b,-a),(-a,-b),(-2*d,0),(-a,b),(-b,a),
             (0,2*d),(b,a),(a,b),(2*d,0),(a,-b),(b,-a)]
        _outline(pen,[(cx+x+m.lean*.9*y,cy+y) for x,y in pts])
    else:
        _outline(pen,bar)
        if c=='÷':
            # The dot pair follows the italic axis, but each dot is round.
            points=m.glyph('.').coordinates
            x0,y0=points[0]
            x1,y1=points[16]
            scale=.92
            r=(x0-x1)*scale/2
            height=t/2+510+r
            for offset in (height,-height):
                m.copy(pen,'.',xx=scale,yy=scale,
                       dx=cx+offset*m.lean-(x0+x1)*scale/2,
                       dy=cy+offset-(y0+y1)*scale/2)
    return m.width('+')


def draw(c,m,pen):
    if c=='¢':return _cent(m,pen)
    if c=='¥':return _yen(m,pen)
    if c in '×÷−':return _math(c,m,pen)
    raise KeyError(c)
