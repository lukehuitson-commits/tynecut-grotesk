"""Quadratic arc primitives for the Tynecut family."""
from math import sin, cos, pi
def arc(x,y,rx,ry,start,end,steps):
    step=(end-start)/steps
    # Tangents at both endpoints meet on the radius at the mid-angle.
    k=1/cos(step/2)
    out=[]
    for j in range(steps):
        a=start+(j+.5)*step
        b=start+(j+1)*step
        out.append(f'Q{x+k*rx*cos(a):.7f} {y+k*ry*sin(a):.7f} {x+rx*cos(b):.7f} {y+ry*sin(b):.7f}')
    return ' '.join(out)+' '
