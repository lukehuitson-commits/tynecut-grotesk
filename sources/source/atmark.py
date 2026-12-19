"""At sign. A continuous spiral ending in a single-storey bowl."""
from math import tan,radians,sqrt,sin,cos,asin,pi
from roundfig import Path,ring,K

def design(c,w,angle):
    assert c=='@'
    i=w//200-1
    width=(970,988,1008,1028)[i]
    C=width/2.
    X=C-(41,43,45,47)[i]
    Y=274.
    v=(66,89,108,124)[i]
    h=(61,81,100,114)[i]
    t=(68,93,115,131)[i]
    flat=(63,86,106,124)[i]
    R=C-51
    H=438.
    r=R-v
    u=H-h
    a=(199,202,206,209)[i]
    b=(208,210,212,214)[i]
    dx,dy=a-t,b-flat
    stem=X+dx
    edge=X+a
    # Place the endpoint on an ellipse and clip it with the angle axis.
    level=16
    slope=tan(radians(angle))
    inner=asin((level-Y)/u)
    x0=r*cos(inner)
    lo,hi=-pi/2,0
    for _ in range(40):
        t0=(lo+hi)/2
        if Y+H*sin(t0)<level-(R*cos(t0)-x0)*slope:lo=t0
        else:hi=t0
    outer=(lo+hi)/2
    def terminal(radius,height,theta):
        k=4/3*tan((theta+pi/2)/4)
        p=C+radius*cos(theta)
        q=Y+height*sin(theta)
        bend=1+sin(theta)-cos(theta)*k
        lead=radius*K*sqrt(bend/(1-K))
        return p,q,p+radius*sin(theta)*k,q-height*cos(theta)*k,C+lead,Y-height
    x,y,x1,y1,x2,y2=terminal(R,H,outer)
    s=Path(x,y)
    s.curve(x1,y1,x2,y2,C,Y-H).arc(C-R,Y).arc(C,Y+H,False)
    J=X+251
    floor=Y-b+4
    # Use a shared radius at the right-hand extremum of the loop.
    # An asymmetric pair of quarters bends towards the smaller hook.
    def turn(radius,height,hookx,hooky,outer):
        head=Y+height
        flank=Y+58
        up=head-flank
        down=flank-hooky
        side=C+radius
        reach=side-hookx
        ka=.535 if outer else .518
        kb=.535
        left=K*radius*sqrt(up*(1-ka)/(height*(1-K)))
        above=ka*up
        below=above*sqrt(reach*(1-kb)/(radius-left))
        low=kb*reach
        if outer:
            s.curve(C+left,head,side,flank+above,side,flank)
            s.curve(side,flank-below,hookx+low,hooky,hookx,hooky)
        else:
            s.curve(hookx+low,hooky,side,flank-below,side,flank)
            s.curve(side,flank+above,C+left,head,C,head)
        return 1.5*low**2/(down-below)
    rho=turn(R,H,J,floor,True)
    depth=(70,63,54,47)[i]
    meet=stem+(18,22,26,29)[i]
    d=.44*(J-meet)
    s.curve(J-d,floor,meet+(22,26,30,31)[i],floor+1.5*d*d/rho,meet,Y-b+depth)
    def shoulder(span):
        lead=.408*span
        return lead,(lead/(a*K))**2*b*(1-K)
    d,h2=shoulder(meet-X)
    s.curve(meet-.302*(meet-X),Y-b+h2,X+d,Y-b,X,Y-b)
    s.arc(X-a,Y).arc(X,Y+b,False)
    dep=(59,46,35,26)[i]
    d,h2=shoulder(dx)
    s.curve(X+d,Y+b,stem-.3*dx,Y+b-h2,stem,Y+b-dep)
    s.line(stem,Y+b).line(edge,Y+b-t*slope)
    inside=J+13
    rise=floor+h
    s.line(edge,rise+54)
    s.curve(edge,rise+20,inside-(35,35,34.5,34)[i],rise,inside,rise)
    turn(r,u,inside,rise,False)
    s.arc(C-r,Y).arc(C,Y-u,False)
    x,y,x1,y1,x2,y2=terminal(r,u,inner)
    s.curve(x2,y2,x1,y1,x,y)
    return width,(s.close(),ring(X,Y,dx,dy)),(1,)
