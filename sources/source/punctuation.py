"""Punctuation masters. Coordinates are 1/1000 em, including the bearings."""
from math import tan, radians, pi
from tyne import arc

marks='…·•[]{}‘’“”'
def nut(w):
    """Hexagonal nut with a circular counter, centred on the numerals."""
    from math import cos
    i=w//200-1
    # Match the previous advance and centre on the lining figures.
    half=(164,190,218,244)[i]
    x,y=half+85,350
    # The nut is fixed hardware. Keep the four bevels at the signature
    # 28 degrees even when the live terminal cuts are set to zero.
    slope=radians(28)
    side=half/(2*cos(slope))
    peak=side+half*tan(slope)
    vertices=((0,peak),(half,side),(half,-side),(0,-peak),(-half,-side),(-half,side))
    body='M'+' L'.join(f'{x+u:.7f} {y+v:.7f}' for u,v in vertices)+'Z'
    # Match the vertical strokes of 1 and 0 at every weight master.
    wall=(72,103,135,166)[i]
    r=half-wall
    counter=f'M{x+r} {y} '+arc(x,y,r,r,0,2*pi,16)+'Z'
    return 2*x,(body,counter),(1,)

def design(c,w,angle):
    i=w//200-1
    slope=tan(radians(angle))
    if c in '…·•':
        # Full stops and interpuncts share the radius of the original dot.
        r=75+(w-600)*.074
        advance=(218,244,266,286)[i]
        if c=='•':
            r=(105,126,145,162)[i]
            advance=2*r+170
        y=68 if c=='…' else 260
        n=3 if c=='…' else 1
        paths=[]
        for j in range(n):
            x=advance*(j+.5)
            paths.append(f'M{x+r:.7f} {y} '+arc(x,y,r,r,0,-2*pi,16)+'Z')
        return n*advance, tuple(paths), ()
    if c in '‘’“”':
        # A short upright runs into a constant-width circular hook.
        # The return ends on a radius. Rotate each closing
        # mark through half a turn to produce its opening partner.
        from math import sin, cos
        stroke=(61,82,106,130)[i]
        radius=(119,123,127,133)[i]
        turn=radians(62)
        small=radius-stroke/2
        large=radius+stroke/2
        width=large-small*cos(turn)
        gap=(59,54,50,46)[i]
        pad=(53,51,49,47)[i]
        n=2 if c in '“”' else 1
        advance=pad*2+width*n+gap*(n-1)
        high=700+11*min(1,angle/18)
        low=(488,475,463,450)[i]
        cy=low+large*sin(turn)
        paths=[]
        for j in range(n):
            x=pad+j*(width+gap)
            # Rotate around the centre of this one mark within the pair.
            rot=c in '‘“'
            cx=x+(large if rot else width-large)
            y=high+low-cy if rot else cy
            d=-1 if rot else 1
            t=pi if rot else 0
            def point(r,h):return f'{cx+r*d:.7f} {y+h*d:.7f}'
            paths.append('M'+point(large,high-cy)+'L'+point(large,0)+
                arc(cx,y,large,large,t,t-turn,8)+
                'L'+point(small*cos(turn),-small*sin(turn))+
                arc(cx,y,small,small,t-turn,t,8)+
                'L'+point(small,high-cy-stroke*slope)+'Z')
        return advance,tuple(paths),()
    # The brackets follow the vertical centre of the parentheses.
    mid=285
    height=(421,431,438,449)[i]
    top=mid+height
    bot=mid-height
    stem=(63,86,107,127)[i]
    bar=(58,79,96,112)[i]
    pad=61
    if c in '[]':
        edge=(198,219,244,269)[i]
        adv=pad*2+edge
        def p(x,y):return f'{pad+(edge-x if c=="]" else x):.6f} {y:.6f}'
        cut=slope*bar
        points=[(0,bot),(0,top),(edge-cut,top),(edge,top-bar),(stem,top-bar),
                (stem,bot+bar),(edge,bot+bar),(edge-cut,bot)]
        return adv,('M'+' L'.join(p(*v) for v in points)+'Z',),()
    if c in '{}':
        from math import acos
        # Concentric arcs make a parallel stroke from the angled tips
        # to the centre. Each curve meets its upright on a vertical tangent.
        edge=(310,336,363,391)[i]
        adv=2*pad+edge
        x=(87,92,96,99)[i]
        z=edge-(67,74,83,93)[i]
        r=z-x
        u=height-r
        # The two radii centred on (t,y) pass through (0,stem/2) and
        # (stem,0), so the cusp and flat face are also a stem width apart.
        rise=2*x-stem/4
        t=(x*x-rise*rise)/(2*x)
        h=x-t
        y=rise+stem/2
        f=acos(-t/h)
        cut=stem*slope/2
        a=acos(y/(h+stem))
        sign=1 if c=='{' else -1
        def X(v):return pad+(v if c=='{' else edge-v)
        def line(x,y):return f'L{X(x):.6f} {mid+y:.6f} '
        def bend(xx,yy,r,start,end):
            return arc(X(xx),mid+yy,sign*r,r,start,end,4)
        q=pi/2
        path=(f'M{X(0)} {mid+stem/2} '+
            bend(t,y,h,-f,0)+line(x,u)+bend(z,u,r,pi,q)+
            line(edge-cut,height)+line(edge+cut,height-stem)+line(z,height-stem)+
            bend(z,u,r-stem,q,pi)+line(x+stem,y)+bend(t,y,h+stem,0,a-q)+
            bend(t,-y,h+stem,q-a,0)+line(x+stem,-u)+bend(z,-u,r-stem,pi,3*q)+
            line(edge+cut,stem-height)+line(edge-cut,-height)+line(z,-height)+
            bend(z,-u,r,-q,-pi)+line(x,-y)+bend(t,-y,h,0,f)+'Z')
        return adv,(path,),()
    raise KeyError(c)
