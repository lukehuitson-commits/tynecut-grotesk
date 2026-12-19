"""Camber H, in thousandths of an em."""
from math import pi, sin, cos, tan, asin
alternates=[('H.camber','uni0048.camber','Camber',577,[0,5,7,12])]
holes=set()
extra_cuts={}

def pt(z):return f'{z.real:.6f} {z.imag:.6f}'
def oval(cx,cy,a,b):
    def pos(t):return complex(cx+a*cos(t),cy+b*sin(t))
    def dr(t):return complex(-a*sin(t),b*cos(t))
    def arc(s,e):
        d=4/3*tan((e-s)/4)
        return 'C'+' '.join(map(pt,(pos(s)+d*dr(s),pos(e)-d*dr(e),pos(e))))
    return pos,arc

def design(c,w):
    i=w//200-1
    stem=(70.8,100.4,130.,159.6)[i]
    l=65-stem/2
    cap=700-l
    a,b=l+stem,577-l-stem
    q=pi/2
    if c=='H.camber':
        # The two edges are concentric. The rise eases off in the heavy cuts.
        x=288.5
        radius=(298,291,284,278)[i]
        y=(394,391,387,383)[i]-radius
        def bar(r,direction):
            point,arc=oval(x,y,r,r)
            span=asin((x-a)/r)*direction
            return f'V{point(q+span).imag}'+arc(q+span,q)+arc(q,q-span)
        low=bar(radius-stem*.48,1)
        high=bar(radius+stem*.48,-1)
        return (f'M{l} {l} H{a}'+low+f'V{l} H{577-l} V{cap} H{b}'+high+f'V{cap} H{l}',)
    raise KeyError(c)
