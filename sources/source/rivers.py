"""Span A. Coordinates in 1/1000 em."""
from math import sqrt, sin, cos, asin, tan

alternates=[
 ('A.span','uni0041.spanA','Span',650,[0,5]),
]
holes={('A.span',1)}
extra_cuts={}

def design(c,w):
    i=w//200-1
    s=(70.8,100.4,130.,159.6)[i]
    lo=65-s/2
    cap=700-lo
    if c=='A.span':
        x=325
        edge=(52,31,10,-11)[i]
        apex=(53,64,74,85)[i]
        foot=edge+(74,105,136,166)[i]
        h=(611,569,538,510)[i]
        def arch(radius,middle,left):
            # Concentric circular crossbar in two halves.
            u=x-left
            y=middle-radius+sqrt(radius*radius-u*u)
            theta=asin(u/radius)
            d=4/3*tan(theta/4)*radius
            a=d*cos(theta)
            b=d*sin(theta)
            return (f'L{left} {y} C{left+a} {y+b} {x-d} {middle} {x} {middle} '
                    f'C{x+d} {middle} {650-left-a} {y+b} {650-left} {y}')
        radius=(243,223,201,181)[i]
        hlow=247-.5*s
        def join(r,peak):
            # Both ends hit the same uninterrupted diagonal on each side.
            a,b=0.,min(r-.01,x-foot)
            for _ in range(36):
                mid=.5*(a+b)
                y=peak-r+sqrt(r*r-mid*mid)
                if (x-foot)*(h-y)/(h-lo)>mid:a=mid
                else:b=mid
            return x-mid
        xlow=join(radius,hlow)
        xhi=join(radius+s*.88,hlow+s*.88)
        lower=arch(radius,hlow,xlow)
        upper=arch(radius+s*.88,hlow+s*.88,xhi)
        out=(f'M{edge} {lo} H{foot} '+lower+
             f'L{650-foot} {lo} H{650-edge} L{x+apex} {cap} H{x-apex}Z')
        return out,f'M{x} {h} '+upper+'Z'
    raise KeyError(c)

def soften(spans):
    """Inscribe a single tangent arch between the existing inner diagonals."""
    # Work in the finished geometry so the alignment and the foot cuts
    # cannot move the spring points. Both sides share one circle.
    top=spans[7][2]
    foot,_,knee=spans[1]
    d=(knee-foot)/abs(knee-foot)
    theta=asin(d.imag)
    intercept=foot.real+(top.imag-foot.imag)*d.real/d.imag
    radius=(top.real-intercept)/tan(theta/2)
    center=top-1j*radius
    def radial(t):return complex(sin(t),cos(t))
    spring=center+radius*radial(-theta)
    assert 0<abs(foot-spring)<abs(foot-knee)
    step=theta/7
    control=radius/cos(step/2)
    points=[center+radius*radial(i*step) for i in range(-7,8)]
    points[7]=top
    curves=[(a,center+control*radial((i-6.5)*step),b)
            for i,(a,b) in enumerate(zip(points,points[1:]))]
    spans[1:15]=[(foot,None,points[0]),*curves,(points[-1],None,spans[14][2])]
