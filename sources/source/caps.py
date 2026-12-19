"""Uppercase optical masters, coordinates in thousandths of an em.
Weight values index the four original drawing widths, independently of
the user-facing axis. Offsets here are applied before straight end cuts.
"""
from math import hypot, sin, cos, tan, atan2, asin, pi, sqrt

def paths(c,w):
    """Construct the Q as two parallel ovals intersected by a uniform tail.
    Maintaining the tangents on either side of the join avoids pinching
    the counter when the light master opens up.
    """
    if c!='Q': return None
    t,x0,x1={200:(70.8,407,604),400:(100.4,398,615),
              600:(130,387,626),800:(159.6,377,637)}[w]
    tail=.96*t/sqrt(2)
    # Preserve previous left-side spacing next to sloped terminals.
    shift=4
    centre=625
    def point(z):
        return f'{z.real:.6f} {z.imag:.6f}'
    def edge(x,k):
        return 'L'+point(complex(x+shift+k*tail/2,centre-x+k*tail/2))
    def contour(inner):
        radius=65-t/2+(t if inner else 0)
        a,b=340-radius,362-radius
        def p(theta):
            return complex(340+shift+a*cos(theta),350+b*sin(theta))
        def tangent(theta):
            return complex(-a*sin(theta),b*cos(theta))
        def arc(start,end):
            d=4/3*tan((end-start)/4)
            return 'C'+' '.join(map(point,[p(start)+d*tangent(start),
                                 p(end)-d*tangent(end),p(end)]))
        def join(k):
            return asin((centre+tail*k-690)/hypot(a,b))-atan2(a,b)
        q=pi/2
        begin='M'+point(p(-q))
        if inner:
            return (
                    begin+arc(3*q,2*q)+arc(2*q,q)+arc(q,0)+arc(0,join(1))+
                    edge(x0,1)+edge(x0,-1)+'L'+point(p(join(-1)))+arc(join(-1),-q)+'Z')
        return (begin+arc(-q,join(-1))+edge(x1,-1)+edge(x1,1)+
                'L'+point(p(join(1)))+arc(join(1),0)+arc(0,q)+arc(q,2*q)+arc(2*q,3*q))
    return contour(False),contour(True)

def revise(c,j,L,w,nodes):
    if len(c)!=1 or c not in 'ABCDJKMNPRVWXZ': return
    n=nodes
    def master(light,regular,bold,black):
        return {200:light,400:regular,600:bold,800:black}[w]
    t=master(70.8,100.4,130.,159.6)
    def x(i): return n[i].real
    def y(i): return n[i].imag
    def X(i,v): n[i]=complex(v,y(i))
    def Y(i,v): n[i]=complex(x(i),v)
    def pair(i,k,centre,halfWidth,height):
        n[i]=complex(centre-halfWidth,height)
        n[k]=complex(centre+halfWidth,height)
    if c=='A':
        # Relate the apex and the lower portions of the two legs.
        # Leave a little light where the sides meet in the black cut.
        foot=master(74,105,136,166)
        if j==0:
            X(1,x(0)+foot)
            X(4,x(5)-foot)
            X(2,x(1)+.35*(y(2)-y(1)))
            X(3,x(4)-.35*(y(3)-y(4)))
        else:
            pair(0,2,325,master(130,110,89,69),y(0))
            n[1]=complex(325,master(606,565,534,507))
    elif c=='B':
        if j==0:
            # Move the waist out to support the two right-hand bends.
            n[3]=complex(master(425,441,460,481),master(355,357,359,362))
        else:
            X(3,x(3)+master(2,2,1,0))
    elif c=='C':
        # Move the inner apex with its two vertical tangent handles.
        d=master(9,8,7,6)
        X(4,x(4)-d)
        L[3][1]-=d
        L[4][0]-=d
        for segment,handle in ((3,1),(4,0)):
            controls=list(L[segment][2])
            a,b=controls[handle]
            controls[handle]=(a-d,b)
            L[segment][2]=tuple(controls)
        X(2,x(2)+master(3,3,2,1))
        X(6,x(6)+master(3,3,2,1))
    elif c=='D' and j:
        X(3,x(3)+master(2,1,0,0))
    elif c=='J':
        Y(5,y(5)-master(2,2,1,0))
    elif c=='K':
        # Re-align the ascending diagonal, including the short section
        # below the junction, with the upper arm.
        m=master(.9,.89,.88,.87)
        width=master(69,97,125,152)*hypot(1,m)
        yTop=y(8)
        Y(7,yTop)
        X(8,x(7)-width)
        Y(9,yTop-(x(8)-x(9))/m)
        Y(2,yTop-(x(7)-x(2))/m)
        Y(3,yTop-(x(7)-x(3))/m)
        Y(6,yTop-(x(7)-x(6))/m)
    elif c=='M':
        # The inner slashes run parallel even at the acute stem joins.
        h=y(8)-y(0)
        centre=366
        half=master(46,55,67,79)
        width=master(70,98,125,150)
        inset=master(98,146,202,257)
        slant=(centre-half-x(1))/(h-inset)
        dx=width*hypot(1,slant)
        pair(3,4,centre,half,y(0))
        pair(2,5,centre,centre-x(1),y(0)+(centre-half-x(1))/slant)
        pair(11,9,centre,half+h*slant-dx,y(8))
        Y(10,y(0)+(dx-half)/slant)
    elif c=='N':
        # Draw both sides using the same diagonal instead of allowing
        # the acute corner offset to change the angle independently.
        h=y(5)-y(0)
        width=master(70,99,128,155)
        extra=master(22,18,13,10)
        X(3,x(6)-extra)
        X(8,x(1)+extra)
        m=(x(3)-x(8)+width*1.18)/h
        for _ in range(5): m=(x(3)-x(8)+width*hypot(1,m))/h
        Y(2,y(0)+(x(3)-x(1))/m)
        Y(7,y(5)-(x(6)-x(8))/m)
    elif c=='P' and not j:
        X(1,x(0)+t)
        X(2,x(1))
    elif c=='R' and not j:
        n[6]+=master(4,3,2,1)-1j*master(4,3,2,1)
        X(5,x(5)-master(5,4,3,2))
    elif c=='V':
        m=(x(0)-x(6))/(y(6)-y(0))
        width=master(70,99,128,155)*hypot(1,m)
        X(5,x(6)+width)
        X(3,x(2)-width)
        Y(4,y(0)+(width-.5*(x(1)-x(0)))/m)
    elif c=='W':
        # Solve each V at the point where both offset strokes meet.
        h=y(5)-y(0)
        centre=457
        m=(x(0)-x(12))/h
        half=master(41,54,66,78)
        outside=master(70,99,128,156)*hypot(1,m)
        inside=master(70,98,125,151)
        base=master(95,119,148,175)
        s=(centre-half-x(0)-base+inside)/h
        for _ in range(5): s=(centre-half-x(0)-base+inside*hypot(1,s))/h
        width=inside*hypot(1,s)
        rise=(outside+width-base)/(s+m)
        pair(11,6,centre,centre-x(12)-outside,y(5))
        pair(10,7,centre,centre-x(0)-outside+m*rise,y(0)+rise)
        pair(9,8,centre,half,y(5))
        pair(1,3,centre,centre-x(0)-base,y(0))
        Y(2,y(5)-(width-half)/s)
    elif c=='X':
        # Equalise both diagonals while keeping the crossover high.
        bottom,top=y(1),y(7)
        centre=311
        m=(x(4)-centre)/(y(5)-bottom+1)
        width=master(69,97,125,153)
        for _ in range(5):
            m=(x(4)-centre-width*hypot(1,m)/2)/(y(5)-bottom)
        span=width*hypot(1,m)
        pair(0,4,centre,x(4)-centre,bottom)
        pair(1,3,centre,x(4)-centre-span,bottom)
        pair(10,6,centre,(top-y(5))*m+span/2,top)
        pair(9,7,centre,(top-y(5))*m-span/2,top)
        pair(11,5,centre,span/2,y(5))
        n[2]=complex(centre,y(5)-span/(2*m))
        n[8]=complex(centre,y(5)+span/(2*m))
    elif c=='Z':
        Y(3,y(2))
        Y(8,y(7))
