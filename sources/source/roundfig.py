"""Regular decimal figures. The coordinates here include overshoot.
A single cubic per quadrant gives the open and closed bowls the same turn.
"""
from math import tan,radians,sqrt
from functools import lru_cache
digits='0235689'
K=.558

class Path:
    def __init__(self,x,y,rotate=False):
        self.rotate=rotate
        self.x,self.y=x,y
        self.s='M'+self.point(x,y)
    def point(self,x,y):
        if self.rotate:x,y=546-x,700-y
        return f'{x:.7f} {y:.7f}'
    def line(self,x,y):
        self.s+='L'+self.point(x,y)
        self.x,self.y=x,y
        return self
    def curve(self,a,b,c,d,x,y):
        self.s+='C'+self.point(a,b)+' '+self.point(c,d)+' '+self.point(x,y)
        self.x,self.y=x,y
        return self
    def arc(self,x,y,horizontal=True,kx=K,ky=K):
        # Quarter bowl, with horizontal and vertical tangent handles.
        a,b=self.x,self.y
        dx,dy=(x-a)*kx,(y-b)*ky
        if horizontal:return self.curve(a+dx,b,x,y-dy,x,y)
        return self.curve(a,b+dy,x-dx,y,x,y)
    def close(self):return self.s+'Z'

def ring(x,y,rx,ry,rotate=False,kx=K,ky=K):
    q=Path(x,y-ry,rotate)
    q.arc(x+rx,y,True,kx,ky).arc(x,y+ry,False,kx,ky)
    q.arc(x-rx,y,True,kx,ky).arc(x,y-ry,False,kx,ky)
    return q.close()

def radius(arm,drop):
    # At a cubic endpoint the radius is 3/2 * handle^2 / normal offset.
    return 1.5*arm**2/drop

def arm_for(rho,drop):
    return sqrt(rho*drop/1.5)

def join_spine(q,corner,rho):
    # Continue the crest's curvature right up to the turn toward the
    # spine. Only the intersection with the upright has a sharp corner.
    span=q.x-corner.real
    arm=.36*span
    q.curve(q.x-arm,q.y,corner.real+.305*span,q.y-1.5*arm**2/rho,
            corner.real,corner.imag)

@lru_cache(None)
def paths(c,w):
    i=w//200-1
    r=(600-w)*.074
    v=(72,103,135,166)[i]
    h=(67,94,122,144)[i]
    m=(63,89,115,127)[i]
    top,base=712.,-12.
    if c=='0':
        # Broaden the crown relative to a simple tall ellipse. Leave the
        # sides curved and carry the same rhythm through the counter.
        kx=(.61,.605,.60,.595)[i]
        return (ring(279,350,279-r,362,False,kx,.63),
                ring(279,350,279-r-v,362-h,False,kx-.004,.63))
    if c=='2':
        # Continue the same round shoulder into a tangent diagonal.
        cx,cy=264.,493.
        right=515-r
        join=60+.9*v
        x,y=326-r*.55,242+r*.85
        a,b=236+r*.57,335-r*.83
        q=Path(r,0)
        q.line(520-r,0).line(520-r,h).line(join,h)
        q.curve(join+18,h+33,x-(x-join)*.47,y-(x-join)*.47*61/89,x,y)
        q.curve(x+133.5,y+91.5,right,386,right,cy)
        q.arc(cx,top,False).arc(12+r,cy).line(12+r+v,cy)
        q.arc(cx,top-h,False).arc(right-v,cy)
        q.curve(right-v,436-r*.58,a+82,b+56,a,b)
        q.curve(a-123,b-84,r,159-r*.5,r,38)
        return (q.close(),)
    if c in ('3','8'):
        # Both digits use the same vertical zones and waist angles.
        x=277. if c=='8' else 266.5
        W=360.
        H=(68,91,113,130)[i]
        bar=(62,84,102,116)[i]
        lo,hi=W-bar/2,W+bar/2
        b,t=base+H,top-H
        y,z=(lo+b)/2,(hi+t)/2
        ry,uy=(lo-b)/2,(t-hi)/2
        rx,ux=ry/.835,uy/.806
        R=((268. if c=='8' else 266.5)-r)
        U=R-17
        depth=(106,114,122,129)[i]
        side=x+R-depth
        q=Path(x,base)
        q.arc(x+R,y,True)
        def waist():
            # Draw the complete right waist once. Mirror its handles on
            # the left of 8 so every exterior cusp has the same angle.
            slope=tan(radians(28))
            s=depth*.47
            d=(depth-17)*.47
            return [((x+R,y+.57*(W-y)),(side+s,W-s*slope),(side,W)),
                    ((side+d,W+d*slope),(x+U,z-.57*(z-W)),(x+U,z))]
        segments=waist()
        for p,a,e in segments:q.curve(*p,*a,*e)
        q.arc(x,top,False)
        if c=='8':
            q.arc(x-U,z)
            for p,a,e in reversed([((x+R,y),*segments[0][:2]),((side,W),*segments[1][:2])]):
                q.curve(2*x-e[0],e[1],2*x-a[0],a[1],2*x-p[0],p[1])
            q.arc(x,base,False)
            return q.close(),ring(x,y,rx,ry),ring(x,z,ux,uy)
        q.arc(x-U,z-6).line(x-ux,z-6)
        q.arc(x,t,False).arc(x+ux,z).arc(x,hi,False)
        arm=193+r*.5
        q.line(arm,hi).line(arm,lo).line(x,lo)
        q.arc(x+rx,y).arc(x,b,False).arc(x-rx,y+10)
        q.line(x-R,y+10).arc(x,base,False)
        return (q.close(),)
    if c in ('5','6','9'):
        # Five opens the same lower bowl. Nine is a half-turn of the entire
        # six, including the spine corner and every point of the counter.
        five=c=='5'
        rot=c=='9'
        x=266. if five else 273.
        R=x-r
        rx=R-v
        ry=rx*(.88,.87,.86,.86)[i]
        y=base+h+ry
        roof=y+ry+m
        q=Path(x,base,rot)
        # Allow a full sweep between the spine and crest even where
        # the upright widens. The crest moves away from the stem while
        # the counter, right edge, foot and stroke endings stay fixed.
        kx=K if five else (.594,.582,.569,K)[i]
        vy=K*(roof-base)*.5
        q.curve(x+kx*R,base,x+R,y-vy,x+R,y)
        shift=((7, 16, 25, 34) if five else (4, 10, 17, 24))[i]
        horiz=0.541*(R-shift)
        # Match both radii at the vertical tangent, using the ratio
        # of control offsets on the two sides of the right extremum.
        vert=vy*sqrt((R-shift-horiz)/(R-kx*R))
        q.curve(x+R,y+vert,x+shift+horiz,roof,x+shift,roof)
        crest=radius(horiz,roof-y-vert)
        foot=radius(kx*R,y-base-vy)
        if five:
            # Let the arc meet the straight edge of the inclined stem.
            rake=.123
            end=roof-(37,31,25,20)[i]
            x1=86+r
            x2=x1+v
            corner=complex(x2-rake*(700-end),end)
            join_spine(q,corner,crest)
            q.line(x2-rake*h,700-h).line(489-r,700-h).line(489-r,700)
            q.line(x1,700)
            knee=y+ry*.50
            q.line(x1-rake*(700-knee),knee).line(x-rx*.84,knee-9)
            hole=radius(K*rx,ry*(1-K))
            q.curve(x-rx*.60,y+ry-1.5*(.30*rx)**2/hole,x-rx*.30,y+ry,x,y+ry)
            q.arc(x+rx,y).arc(x,y-ry,False)
            # Both short left arcs end flat, with their curvature
            # matched to the adjoining quarter at the lower pole.
            q.arc(x-rx,y-27,True,arm_for(hole,(ry-27)*(1-K))/rx,K)
            q.line(r,y-27).arc(x,base,False,arm_for(foot,(y-base-27)*(1-K))/R,K)
            return (q.close(),)
        tip=525.
        inside=r+v
        end=roof-(75,63,52,43)[i]
        join_spine(q,complex(inside,end),crest)
        tangent=complex(.038,1)
        tangent/=abs(tangent)
        # Let the inside of the hook turn progressively towards the tip.
        # Match the crown while keeping the bend even along the short arc.
        u=complex(q.x,q.y)+tangent*((top-h-q.y)*(.635,.619,.585,.575)[i])
        reach=(290-inside)*(.54,.522,.513,.508)[i]
        q.curve(u.real,u.imag,290-reach,top-h,290,top-h)
        # At the head, balance the left and right arcs on each boundary.
        inner_radius=radius(reach,top-h-u.imag)
        end_x=530-r-v
        offset=(top-h-tip)*(.43,.422,.416,.43)[i]
        q.curve(290+arm_for(inner_radius,offset),top-h,
                end_x-(.075,.117,.171,.212)[i]*(end_x-290),top-h-offset,end_x,tip)
        q.line(530-r,tip)
        # Start at the foot. Match the whole left flank, and then
        # the right-hand crown, using one radius per shared extremum.
        flank=(315,316,319,323)[i]
        vertical=.608*(flank-base)
        horizontal=arm_for(foot,flank-base-vertical)
        side=radius(vertical,R-horizontal)
        shoulder=(.628,.625,.62,.615)[i]
        upper=arm_for(side,(1-shoulder)*(290-r))
        crown=radius(shoulder*(290-r),top-flank-upper)
        q.curve(512-r,645-r,290+arm_for(crown,top-645+r),top,290,top)
        q.arc(r,flank,True,shoulder,upper/(top-flank))
        q.curve(r,flank-vertical,x-horizontal,base,x,base)
        return q.close(),ring(x,y,rx,ry,rot)
    raise KeyError(c)
