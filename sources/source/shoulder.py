"""Arc shoulders shared by n, h, m and u. Dimensions in 1/1000 em."""
from math import asin, sin, cos, tan, pi

def design(c,w):
    i=w//200-1
    s=(70.8,100.4,130.0,159.6)[i]
    inset=65-s/2
    left=inset+s
    cap=(747 if c=='h' else 508)
    crest=519
    ceiling=(424,411,395,380.2)[i]+inset
    dx=316.5 if c=='m' else 0
    middle=381.5 if dx else 396
    z=middle+s/2
    cx=(65+middle)/2
    # A single elliptical shoulder traverses the left join and crown.
    # The optical centre advances slightly with the weight.
    ox=cx+(9,14,20,25)[i]
    oy=(293 if dx else 286)+inset
    rx,ry=z-ox,crest-oy
    def pt(x,y):
        if c=='u':x,y=461-x,508-y
        return f'{x:.6f} {y:.6f} '
    def line(x,y):return 'L'+pt(x,y)
    def arc(x,y,a,b,t1,t2):
        k=4/3*tan((t2-t1)/4)
        def at(t,q):return pt(x+a*(sin(t)+q*cos(t)),y+b*(cos(t)-q*sin(t)))
        return 'C'+at(t1,k)+at(t2,-k)+at(t2,0)
    q=pi/2
    def inside(shift):
        x=cx+shift
        r=cx-left
        # The inner sweep is symmetric. Its spring line is raised a little
        # to avoid adding weight to the outer quarter in the heavier cuts.
        y=oy+(4,7,10,12)[i]
        h=ceiling-y
        return (line(x-r,y)+arc(x,y,r,h,-q,0)+arc(x,y,r,h,0,q)
                +line(x+r,0)+line(x+r+s,0))
    p='M'+pt(inset,0)+line(left,0)+inside(0)
    if dx:p+=inside(dx)
    p+=line(z+dx,oy)+arc(ox+dx,oy,rx,ry,q,0)
    if dx:
        u=asin(.5*dx/rx)
        p+=arc(ox+dx,oy,rx,ry,0,-u)+arc(ox,oy,rx,ry,u,0)
    p+=arc(ox,oy,rx,ry,0,asin((left-ox)/rx))+line(left,cap)+line(inset,cap)+'Z'
    return (p,)
