"""Uppercase counters for both Tynecut families. Original 8,000 unit grid.

Each pair of quarters retains all three existing extremal points. The
middle handles are independently sized so unequal quarter widths or heights
do not pull the join out of alignment. The small amount of extra fullness
helps retain the white area in the narrow counters of B and R.
"""
from math import sqrt

STARTS={'J':(15,), 'B':(52,79), 'R':(33,)}
ELLIPSE=4*(sqrt(2)-1)/3
# Fraction of the radius added to a circular cubic handle.
EXTRA={'J':.017,'B':.032,'R':.032}

def quarter(pts,first,vertical,amount):
    a=complex(*pts[first])
    b=complex(*pts[first+12])
    corner=complex(a.real,b.imag) if vertical else complex(b.real,a.imag)
    p=a+amount*(corner-a)
    q=b+amount*(corner-b)
    def at(t):
        u=1-t
        return u*u*u*a + 3*t*u*u*p + 3*t*t*u*q + t*t*t*b
    # Six quadratics fit the original master point layout. Give successive
    # handles matching parity so all five midpoints lie exactly on the grid.
    par=complex((a.real if vertical else b.real)%2,
                (b.imag if vertical else a.imag)%2)
    for j in range(6):
        ctrl=2*at((j+.5)/6) - .5*(at(j/6)+at((j+1)/6))
        value=(ctrl-par)/2
        result=par+2*complex(round(value.real),round(value.imag))
        pts[first+2*j+1]=(int(result.real),int(result.imag))
    for j in range(first+2,first+12,2):
        pts[j]=tuple((s+t)//2 for s,t in zip(pts[j-1],pts[j+1]))

def adjust(c,z,w):
    for i in STARTS[c]:
        amount=ELLIPSE+EXTRA[c]
        quarter(z,i,c=='J',amount)
        quarter(z,i+12,c!='J',amount)
