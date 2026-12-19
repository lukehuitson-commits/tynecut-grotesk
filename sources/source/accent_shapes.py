"""Reusable accent masters drawn in the 1,000 unit design grid, y-up.

The origin is the optical centre at the edge nearest the letter. The narrow
set is for i, j and the plain capital I. The two dots are circles at every
weight. The acute and grave use the full-mitre construction angle.
"""
from math import pi, sin, cos, tan, radians
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.roundTools import otRound

def draw(shape, index, narrow=False):
    pen=TTGlyphPen(None)
    p=lambda *v:tuple(otRound(a*8) for a in v)
    def poly(*points):
        # Clockwise contour
        if sum(x*b-y*a for (x,y),(a,b) in zip(points,points[1:]+points[:1]))>0:
            points=points[::-1]
        pen.moveTo(p(*points[0]))
        for xy in points[1:]:pen.lineTo(p(*xy))
        pen.closePath()
    def circle(x,y,r,inner=False):
        # Eight 45-degree quadratic arcs with exact cardinal extrema.
        step=pi/4*(1 if inner else -1)
        pen.moveTo(p(x+r,y))
        for j in range(8):
            mid=step*(j+.5);end=step*(j+1)
            q=r/cos(step/2)
            pen.qCurveTo(p(x+q*cos(mid),y+q*sin(mid)),p(x+r*cos(end),y+r*sin(end)))
        pen.closePath()
    def M(x,y):pen.moveTo(p(x,y))
    def Q(x,y,a,b):pen.qCurveTo(p(x,y),p(a,b))
    def L(x,y):pen.lineTo(p(x,y))
    def v(a,b,c,d):return (a,b,c,d)[index]
    # Weight changes leave room in each counter at Black.
    if shape in ('acute','grave','hungarumlaut'):
        h=v(144,150,155,159)
        if narrow:h-=10
        double=shape=='hungarumlaut'
        tilt=h*tan(radians(28))
        width=v(71,95,118,138) if not double else v(63,79,94,107)
        if narrow:width*=.81;tilt*=.84
        for x in ([-v(70,77,85,91),v(70,77,85,91)] if double else [0]):
            k=-1 if shape=='grave' else 1
            low=x-tilt*.38*k
            high=x+tilt*.62*k
            poly((low-width*.44,0),(high-width*.56,h),(high+width*.56,h),(low+width*.44,0))
    elif shape in ('circumflex','caron'):
        h=v(133,141,146,150);a=v(157,170,183,194);b=v(34,44,53,63)
        s=v(75,95,115,132);c=v(82,76,69,61)
        fac=v(.61,.64,.68,.70) if narrow else 1
        poly(*[(x*fac,y if shape=='circumflex' else h-y) for x,y in
              ((-a,0),(-b,h),(b,h),(a,0),(a-s,0),(0,c),(-a+s,0))])
    elif shape in ('dot','dieresis'):
        if shape=='dot':
            r=v(47,58,67,75);circle(0,r,r)
        else:
            r=v(44,54,63,71) if not narrow else v(36,42,48,53)
            centre=r+(v(48,45,41,37) if not narrow else v(19,20,20,21))
            for dx in [-centre,centre]:circle(dx,r,r)
    elif shape=='macron':
        a=v(130,142,151,165) if not narrow else v(83,91,99,109)
        h=v(51,69,85,99)
        poly((-a,0),(-a,h),(a,h),(a,0))
    elif shape=='ring':
        r=v(83,90,96,101)
        circle(0,r,r);circle(0,r,v(44,41,37,34),True)
    elif shape=='breve':
        a=v(143,154,171,181);b=a-v(54,73,91,105)
        h=v(124,131,140,144);d=v(48,65,79,92)
        f=.62 if narrow else 1
        M(-a*f,h);L(-b*f,h)
        Q(-.94*b*f,d,0,d);Q(.94*b*f,d,b*f,h);L(a*f,h)
        Q(.95*a*f,0,0,0);Q(-.95*a*f,0,-a*f,h);pen.closePath()
    elif shape=='tilde':
        # Two mirrored arches with a continuous diagonal tangent at the centre.
        a=v(162,174,185,195);s=v(51,68,86,99);h=s+54;f=.62 if narrow else 1
        M(-a*f,6)
        Q((-a+6)*f,h,-.45*a*f,h)
        Q(-.22*a*f,h,0,h-27);Q(.21*a*f,s,.41*a*f,s)
        Q((a-s-4)*f,s,(a-s)*f,h-6);L(a*f,h-6)
        Q((a-6)*f,0,.45*a*f,0);Q(.22*a*f,0,0,27)
        Q(-.21*a*f,54,-.41*a*f,54);Q((-a+s+4)*f,54,(-a+s)*f,6);pen.closePath()
    elif shape=='cedilla':
        # Short neck and open curved hook. Top overlaps the baseline slightly.
        h=v(192,198,204,210);w=v(27,33,40,46);a=v(85,99,109,120)
        M(-w*.72,33);L(w,33);L(w,0);L(w*.23,-51)
        Q(a,-49,a,-119);Q(a,-h,-12,-h);Q(-59,-h,-a+5,-h+18)
        L(-a+18,-h+18+1.53*w)
        Q(-47,-h+1.58*w,-15,-h+1.58*w)
        Q(a-2*w,-h+1.58*w,a-2*w,-120)
        Q(a-2*w,-87,-1.35*w,-99)
        L(-1.55*w,-83);pen.closePath()
    elif shape=='ogonek':
        # Attach to the right hand side of a bowl or to a cut stem.
        w=v(53,70,83,97);h=v(193,202,212,220)
        M(-24,0);L(-18,30);L(28,30);L(28,0);Q(-49,-78,-49,-112)
        Q(-49,-h+w*.82,4,-h+w*.82)
        Q(28,-h+w*.82,50,-h+w*.82+11)
        L(54,-h+12);Q(25,-h,-9,-h)
        Q(-49-w,-h,-49-w,-117);Q(-49-w,-63,-24,0);pen.closePath()
    elif shape in ('comma','turncomma','sidecaron'):
        a=v(42,50,57,62);h=v(149,159,167,175)
        points=[(-a,0),(a,0),(a,-a*1.08),(-a*.35,-h),(-a*1.52,-h),(-a*.55,-a*1.73),(-a,-a*1.73)]
        if shape=='turncomma':points=[(-x,-y) for x,y in points]
        if shape=='sidecaron':points=[(-a*.6,0),(a,0),(-a*.34,-h-11),(-a*1.42,-h-11)]
        poly(*points)
    else:raise KeyError(shape)
    return pen.glyph()
