"""Slashed O and crossed L. The parents are live
variable outlines at the requested instance, in eighths of a design unit."""
from math import hypot
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.roundTools import otRound

def draw(c,w,angle,px,get):
    pen=TTGlyphPen(None)
    small=(20-px)/10
    def v(*values):return values[(300,400,700,900).index(w)]
    def add(g,dx=0,dy=0):
        g.coordinates.translate((otRound(dx),otRound(dy)))
        g.draw(pen,None)
    def poly(*pts):
        points=[(otRound(x),otRound(y)) for x,y in pts]
        if sum(x*b-y*a for (x,y),(a,b) in zip(points,points[1:]+points[:1]))>0:
            points.reverse()
        pen.moveTo(points[0])
        for pt in points[1:]:pen.lineTo(pt)
        pen.closePath()
    def end(width,overlap=True):
        g=pen.glyph()
        if overlap:g.flags[0]|=0x40
        return g,otRound(width)
    if c in 'Øø':
        cap=c=='Ø'
        g,aw=get('O' if cap else 'o')
        # Slightly open the lower-case counter. The diagonal divides
        # a single eye into two, especially small in heavy text.
        if not cap:
            lo=g.endPtsOfContours[0]+1
            points=g.coordinates[lo:]
            x,y=zip(*points)
            mx=(max(x)+min(x))/2;my=(max(y)+min(y))/2
            extra=8*(v(0,1,4,8)+small*v(1,2,3,5))
            for i,(a,b) in enumerate(points,lo):
                g.coordinates[i]=(otRound(a+(a-mx)*extra/(max(x)-mx)),
                                  otRound(b+(b-my)*extra/(max(y)-my)))
        add(g)
        cx=(g.xMin+g.xMax)*.5
        over=8*(v(23,21,19,17) if cap else v(17,15,13,11))
        low=g.yMin-over;high=g.yMax+over
        # The two counters must still read distinctly at Black.
        rise=.79 if cap else .76
        thickness=v(55,73,86,96) if cap else v(48,59,66,70)
        r=4*thickness*hypot(rise,1)*(1-.055*small)
        shift=.5*(high-low)*rise
        poly((cx-shift-r,low),(cx+shift-r,high),(cx+shift+r,high),(cx-shift+r,low))
        return end(aw)
    if c in 'Łł':
        cap=c=='Ł'
        g,aw=get('L' if cap else 'l')
        extra=8*(v(74,78,82,86) if cap else v(65,69,73,77))
        add(g,extra)
        a=g.coordinates
        left=a[0][0]-8*v(95,99,103,107)
        right=a[2][0]+8*(v(171,179,187,195) if cap else v(95,99,103,107))
        x=(a[0][0]+a[2][0])/2
        thick=4*v(63,84,105,124)*(1-.08*small)*hypot(1,.48)
        mid=8*(346 if cap else 352)
        y=lambda t:mid+(t-x)*.48
        poly((left,y(left)-thick),(left,y(left)+thick),(right,y(right)+thick),(right,y(right)-thick))
        return end(aw+extra*(1 if cap else 2))
    raise KeyError(c)
