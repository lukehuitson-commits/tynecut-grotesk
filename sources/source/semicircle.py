"""Lower Tyne arches. Draw only the visible spans of each half circle."""
from math import sqrt, acos, cos, sin, pi

class HalfCircle:
    def __init__(self,axis,radius):
        self.axis=axis
        self.radius=radius
        self.offset=0
    def __call__(self,x):
        # The intersection search can start beyond an endpoint on either
        # side. Both banks are above the baseline in that interval.
        r2=self.radius**2-(x-self.axis)**2
        return sqrt(r2) if r2>=0 else -1
    def at(self,x):
        assert x==self.axis
        return complex(x,self.radius),1+0j
    def foot(self):
        return self.axis+self.radius
    def point(self,angle):
        return self.axis+self.radius*complex(cos(angle),sin(angle))
    def spans(self,x,y):
        if min(x,y)<self.axis<max(x,y):
            yield from self.spans(x,self.axis)
            yield from self.spans(self.axis,y)
            return
        a,b=(acos(max(-1,min(1,(p-self.axis)/self.radius))) for p in (x,y))
        # The controls are intersections of adjacent circle tangents.
        # Every pair has a shared implied on-curve midpoint.
        count=12
        step=(b-a)/count
        distance=self.radius/cos(step/2)
        def control(j):
            t=a+step*(j+.5)
            return self.axis+distance*complex(cos(t),sin(t))
        yield [control(j) for j in range(count)],self.point(b)
    def draw(self,pen,xy,x,y):
        for controls,finish in self.spans(x,y):
            pen.qCurveTo(*map(xy,controls),xy(finish))
