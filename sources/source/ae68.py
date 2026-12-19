"""Tynecut Æ and æ. Build continuous outlines and keep parent sidebearings."""
from math import hypot, tan, radians, sin, cos
from fontTools.pens.ttGlyphPen import TTGlyphPen

def capital(p, w, angle, get):
    a=get('A')[0].coordinates
    gl,width=get('E')
    e=gl.coordinates
    cap=e[1][1]
    stem=e[4][0]-e[0][0]
    # Three E arms keep the original mitres. Share the upright with A.
    m=.485
    foot=a[0][0], a[0][1]
    origin=foot[0]-m*foot[1]
    thickness=stem*hypot(1,m)*.996
    peak={300:5170,400:4920,700:4710,900:4460}[w]
    joint=round(origin + thickness + peak*m)
    offset=joint-e[0][0]
    shift=offset-208
    top={300:2100,400:2240,700:2390,900:2490}[w]
    bar=top-(e[5][1]-e[7][1])*.95
    inner=lambda y:(origin + thickness + m*y,y)
    p.moveTo(foot)
    p.lineTo((origin + m*cap,cap))
    for i in range(2,12):
        x,y=e[i]
        p.lineTo((x+(offset if i in (4,5,8,9) else shift),y))
    p.lineTo((joint,0))
    p.lineTo((joint,bar))
    p.lineTo(inner(bar))
    p.lineTo(inner(foot[1]-tan(radians(angle))*thickness/(1+m*tan(radians(angle)))))
    p.closePath()
    p.moveTo((joint,peak))
    p.lineTo(inner(top))
    p.lineTo((joint,top))
    p.closePath()
    return width+shift

def small(p,w,get):
    a=get('a')[0].coordinates
    gl,width=get('e')
    dx=a[25][0]-gl.coordinates[12][0]
    e=[(x+dx,y) for x,y in gl.coordinates]
    # The two bowls meet at the full width of one stem. Inside, retain
    # the sloping a counter and the straight e crossbar.
    p.moveTo(a[0])
    def run(g,start,end):
        for j in range(start,end,2):p.qCurveTo(g[j+1],g[j+2])
    run(a,0,24)
    p.lineTo(a[25])
    p.lineTo(a[26])
    run(a,26,50)
    p.lineTo(a[51])
    run(a,51,63)
    join=(a[25][0]+e[38][0])*.5
    def arc(start,end,sweep,reverse=False):
        # Fix the tangent at each extremum, fitting six quadratic
        # segments to an elliptical arc up to the shared vertex.
        x,y=start
        theta=radians(sweep)
        rx=(end[0]-x)/sin(theta)
        ry=(end[1]-y)/(1-cos(theta))
        d=theta/6
        def at(t,scale=1):
            return x+rx*sin(t)*scale,y+ry*(1-cos(t)*scale)
        for j in (reversed(range(6)) if reverse else range(6)):
            p.qCurveTo(at((j+.5)*d,1/cos(d*.5)),at((j if reverse else j+1)*d))
    upper=(join+45,{300:3335,400:3420,700:3530,900:3620}[w])
    arc(a[63],upper,67)
    arc(e[24],upper,60,True)
    run(e,24,36)
    p.lineTo(e[37])
    p.lineTo(e[38])
    run(e,38,62)
    p.lineTo(e[63])
    run(e,63,75)
    lower=(join+10,{300:960,400:875,700:765,900:680}[w])
    arc(e[75],lower,61)
    arc(a[90],lower,66,True)
    p.closePath()
    p.moveTo(a[91])
    run(a,91,103)
    p.lineTo(a[104])
    p.lineTo(a[105])
    run(a,105,129)
    p.closePath()
    p.moveTo(e[76])
    p.lineTo(e[77])
    run(e,77,101)
    p.closePath()
    return width+dx

def draw(c,w,angle,px,get):
    p=TTGlyphPen(None)
    adv=capital(p,w,angle,get) if c=='Æ' else small(p,w,get)
    return p.glyph(),round(adv)
