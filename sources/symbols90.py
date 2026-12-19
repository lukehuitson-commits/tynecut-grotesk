"""Spacing accents and signs cut out of the same outlines as the alphabet."""
from math import cos, sin, pi
from core90 import Master

ACCENTS=dict(zip('¨¯´¸ˆˇ˘˙˚˛˜˝','\u0308\u0304\u0301\u0327\u0302\u030c\u0306\u0307\u030a\u0328\u0303\u030b'))
CHARS='°©®™ªº'+''.join(ACCENTS)
ANGULAR='®™ª'

def ring(p,cx,cy,r,inner):
    # Keep the outer and inner circles concentric even in the italic.
    step=pi/12
    for radius,sign in [(r,-1),(inner,1)]:
        def pt(t,d):
            return (cx+cos(t)*d,cy+sin(t)*d)
        p.moveTo((cx+radius,cy))
        for j in range(24):
            p.qCurveTo(pt(sign*step*(j+.5),radius/cos(step/2)),pt(sign*step*(j+1),radius) if j<23 else (cx+radius,cy))
        p.closePath()

def draw(c,m,pen):
    if c in ACCENTS:
        mark=ACCENTS[c]
        g=m.glyph(mark)
        points=[x-m.lean*(y-2032) for x,y in g.coordinates]
        width=max(2600,round((max(points)-min(points)+880)/8)*8)
        dy={'¨':4720,'˙':4720,'¯':4752,'˚':4512,'¸':184,'˛':192}.get(c,4624)
        dx=(width-max(points)-min(points))/2+m.lean*dy
        m.copy(pen,mark,dx=dx,dy=dy)
        return width
    if c=='°':
        pts=m.glyph('%').coordinates
        cy=pts[12][1]
        radius=cy-pts[0][1]
        width=2*radius+640
        ring(pen,width/2+m.lean*(cy-2032),cy,radius,cy-pts[49][1])
        return width
    # A little extra ink compensates for the reduction to superior size.
    if not hasattr(m,'superior'):
        w={300:350,350:500,500:600,700:760,900:900}.get(m.w,m.w)
        m.superior=Master(m.f,w,m.angle,m.opsz)
    s=m.superior
    if c in '©®':
        t=m.glyph('T').coordinates
        stroke=min(626,86+.46*(t[6][0]-t[1][0]))
        width=6456
        cx=width/2+m.lean*(2800-2032)
        ring(pen,cx,2800,2896,2896-stroke)
        letter='C' if c=='©' else 'R'
        g=s.glyph(letter)
        h=3376 if c=='©' else 2864
        scale=h/5696
        dx=cx-(g.xMax+g.xMin)*scale/2+(50 if c=='©' else 0)
        s.copy(pen,letter,xx=scale,yy=scale,dx=dx,dy=2800-2752*scale if c=='®' else 2800-2800*scale)
        return width
    if c=='™':
        scale=.44
        y=5600*(1-scale)
        dx=230+m.lean*(y-(1-scale)*2032)
        offset=scale*s.width('T')+110
        for letter,start in [('T',0),('M',offset)]:
            s.copy(pen,letter,xx=scale,yy=scale,dx=dx+start,dy=y)
        return offset+scale*s.width('M')+460
    letter={'ª':'a','º':'o'}[c]
    scale=3164/4064
    dy=5600-4064*scale
    s.copy(pen,letter,xx=scale,yy=scale,dx=66+m.lean*(dy-(1-scale)*2032),dy=dy)
    return scale*s.width(letter)+132
