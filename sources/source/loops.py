"""Return with a semicircular lower bridge, in thousandths of an em."""
from math import sin,cos,pi,radians,tan
import semicircle

def hit(point,edge,start,end):
    # Intersections of the two contours in the leg, in the counter and at the banks.
    def diff(t):
        x,y=point(t)
        return y-edge(x)
    sign=diff(start)>0
    assert sign!=(diff(end)>0), (point(start),point(end),diff(start),diff(end))
    for _ in range(45):
        u=.5*(start+end)
        if (diff(u)>0)==sign:start=u
        else:end=u
    return (start+end)*.5

def cubic(a,b,c,d,t):
    u=1-t
    z=u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d
    v=3*((b-a)*u*u+2*(c-b)*u*t+(d-c)*t*t)
    return z,v

class Loop:
    """The path runs clockwise from the crown. A quarter of a turn is one unit."""
    def __init__(self,rx,ry):
        self.rx,self.ry=rx,ry
    def ring(self,t):
        v=t*pi/2
        return complex(self.rx*sin(v),350+self.ry*cos(v)),complex(self.rx*cos(v),-self.ry*sin(v))*pi/2
    def __call__(self,t):
        z=self.ring(t)[0]
        return z.real,z.imag

def plot(pen,w,angle,shrink=0):
    i=w//200-1
    rx=362
    rim=(67,93,112,126)[i]
    foot=(64,86,101,112)[i]
    # At text sizes open the upper and lower counters without moving
    # the upper arch or the centre of the deck.
    old_foot=foot
    foot*=1-shrink
    ref_bar=(62,82,96,106)[i]
    U=477-shrink*ref_bar/2
    bar=ref_bar*(1-shrink)
    L=U-bar
    out=Loop(rx,362)
    inn=Loop(rx-rim,362-foot)
    deck=rx+(75,74,78,82)[i]
    slope=tan(radians(angle))*bar/2
    strength=(59,77,86,89)[i]
    lower=old_foot+(201,148,122,103)[i]
    mean=lower+strength/2
    crown=semicircle.HalfCircle(5,mean+bar/2)
    lens=semicircle.HalfCircle(5,mean-bar/2)
    leg,end=crown.foot(),lens.foot()
    def meet(a,y):return hit(a,lambda x:y,0,1)
    u,v=meet(out,U),meet(out,L)
    h,j=meet(inn,U),meet(inn,L)
    a,b=hit(out,crown,1,2),hit(out,lens,1,2)
    e,f=hit(inn,crown,1,2),hit(inn,lens,1,2)
    assert 1<a<b<2 and 1<e<f<2
    side=(69,65,59,53)[i]
    width=round(8*(deck+rx+2*side))
    # Use the same reference position at every TCUT value.
    reference=tan(radians(28))*ref_bar/2
    origin=(width/8-deck-reference-out(-meet(out,477-ref_bar))[0])*.5
    def xy(z):return round(8*(z.real+origin)),round(8*z.imag)
    def move(p):pen.moveTo(xy(complex(*p)))
    def line(x,y):pen.lineTo(xy(complex(x,y)))
    def controls_for(sample,start,stop,n):
        step=(stop-start)/n
        pts=[]
        for m in range(n):
            z,d=sample(start+m*step)
            q,p=sample(start+(m+1)*step)
            left=z+step*d/2
            right=q-step*p/2
            pts.append(xy(left+(right-left)*m/(n-1)))
        return pts
    def spline(sample,start,stop,n):
        pen.qCurveTo(*controls_for(sample,start,stop,n),xy(sample(stop)[0]))
    def arc(shape,start,stop,n=8):
        spline(shape.ring,start,stop,n)
    # On Return the continuous stroke joins the semicircle to the
    # left of its crown. The roll and its offset have a shared tangent
    # and curvature with their respective circular edges.
    # A common twenty-degree span lets the circle run through the
    # crest to the same point in the turn at every weight.
    join=radians(20)
    tangent=complex(cos(join),sin(join))
    def entrance(edge):
        return edge.point(pi/2+join)
    def turn(reach,depth,fraction,reverse=False):
        shape,edge=inn,lens
        # Leave the ring at six o'clock and join the lower arch.
        # Both ends match position, tangent and radius of curvature.
        floor=shape.ring(2)[0]
        peak=entrance(edge)
        west=complex(-reach,floor.imag+depth*(edge.at(edge.axis)[0].imag-floor.imag))
        rb=shape.rx**2/shape.ry
        rt=edge.radius+edge.offset
        d1=(west.imag-floor.imag)*fraction
        h1=((west.imag-floor.imag-d1)*rb*2/3)**.5
        radius=1.5*d1*d1/(reach-h1)
        # Solve for equal curvature at the vertical tangent.
        rise=peak.imag-west.imag
        run=peak.real-west.real
        limit=rise-run*tan(join)
        assert limit>0
        lo,hi=0,limit
        for _ in range(50):
            d2=(lo+hi)/2
            h2=((limit-d2)*cos(join)*rt*2/3)**.5
            if 1.5*d2*d2 < (run-h2*cos(join))*radius:lo=d2
            else:hi=d2
        assert abs(1.5*d2*d2-(run-h2*cos(join))*radius)<.00001
        assert .01<d2/rise<.98
        segments=[(floor,floor-h1,west-1j*d1,west),
                  (west,west+1j*d2,peak-h2*tangent,peak)]
        def sample(t):
            z,d=cubic(*controls,t)
            if reverse:return z,d
            a,b,c,e=controls
            dd=6*((a-2*b+c)*(1-t)+(b-2*c+e)*t)
            # Reach deck thickness at the vertical tangent, then stay
            # parallel all the way over the bridge. Ease the width with
            # zero rate at both ends so the extrema keep their tangents.
            width=bar
            rate=0
            if index==0:
                width=foot+(bar-foot)*t**3*(10-15*t+6*t*t)
                rate=30*(bar-foot)*t*t*(1-t)**2
                # A parallel offset of the inner ellipse has radius rb+foot
                # at the floor. Match the outside to the original true circle.
                k=1.5*(h1/rb)**2
                adjust=3*k*(rb+foot)*(1-(rb+foot)/out.rx)
                width+=adjust*t*t*(1-t)**4
                rate+=adjust*2*t*(1-t)**3*(1-3*t)
            normal=1j*d/abs(d)
            return z+normal*width,d*(1-width*(dd/d).imag/abs(d))+normal*rate
        if reverse:segments=[c[::-1] for c in segments[::-1]]
        for index,controls in enumerate(segments):
            # The counter traverses the upper half of the turn first.
            approach=0 if reverse else 1
            if index!=approach:
                spline(sample,0,1,14 if reverse else 24)
                continue
            n=11 if reverse else 15
            # Join the return to the short circular span as one TrueType
            # spline. Give both sides the same tangent velocity so the
            # join is an implied midpoint even after grid rounding.
            arc=lens if reverse else crown
            count=4
            step=join/count
            tangent_length=arc.radius*tan(step/2)
            factor=2*n*tangent_length/abs(sample(0 if reverse else 1)[1])
            def blend(t):
                q=1-t if reverse else t
                u=q+(factor-1)*q*q*(q-1)
                z,v=sample(1-u if reverse else u)
                return z,v*(1+(factor-1)*q*(3*q-2))
            handles=controls_for(blend,0,1,n)
            short=[]
            for m in range(count):
                a=pi/2+join-(m+.5)*step
                short.append(xy(arc.axis+arc.radius*complex(cos(a),sin(a))/cos(step/2)))
            if reverse:pen.qCurveTo(*short[::-1],*handles,xy(sample(1)[0]))
            else:pen.qCurveTo(*handles,*short,xy(arc.point(pi/2)))
    move(out(-v))
    arc(out,-v,0,12)
    arc(out,0,u,12)
    line(deck-slope,U)
    line(deck+slope,L)
    line(*out(v))
    arc(out,v,1,5)
    arc(out,1,a)
    crown.draw(pen,xy,out(a)[0],leg)
    line(end,0)
    lens.draw(pen,xy,end,out(b)[0])
    arc(out,b,2)
    # The curve arrives at the lower arch with matching curvature.
    depth=(.45213059,.41209460,.43836026,.44007596)[i]
    # Free a little room for the curvature-matched return in the
    # Black optical master. Never move the display return.
    params=(190,165,140,125+50*shrink)[i],depth,(.61,.58,.61,.58)[i]
    turn(*params)
    crown.draw(pen,xy,crown.axis,inn(e)[0])
    arc(inn,e,1)
    arc(inn,1,j,5)
    pen.closePath()
    move(inn(h))
    arc(inn,h,0,12)
    arc(inn,0,-h,12)
    pen.closePath()
    move(inn(2))
    arc(inn,2,f)
    lens.draw(pen,xy,inn(f)[0],lens.axis)
    turn(*params,reverse=True)
    pen.closePath()
    return width
