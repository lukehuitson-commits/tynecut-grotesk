"""Vertical alignment in design units (1000/em, positive up).

Keep stroke expansion along x. Compensate for its vertical component on
the flats and the round extrema before placing the inclined cut planes.
"""
import math

def overshoot(c,angle):
    # Ease in until the shallow cut has enough rise for the whole allowance.
    return (11 if c[0].islower() else 12)*min(1,math.tan(math.radians(angle))/math.tan(math.radians(18)))

def projection(c,j,w,correction):
    """Place outline zones. The waist can stay still while the two outer
    horizontal strokes and their counters move by the same amount."""
    base=c[0]
    inset=(600-w)*.074
    def corrected(p):
        return p+1j*(p.imag/350-1)*correction
    if base in 'bpdqgnhmu&0235689':
        # These shapes already have the new targets in the arc construction.
        return corrected
    if not (base.isalnum() or base in '£!?'):
        return corrected
    if c in ('s','e') and w==800:inset=-12
    if c=='j':return lambda p:p+1j*(inset if p.imag>240 else -inset)
    if c=='r':return lambda p:p+1j*(inset if p.imag>160 else -inset)
    if c=='f':return lambda p:p+1j*(inset if p.imag>200 else -inset)
    if c=='t':return lambda p:p+1j*(inset if p.imag>285 else -inset)
    if c in ('z','Z'):return lambda p:p+1j*(inset if p.imag>(254 if c=='z' else 350) else -inset)
    if c in ('o','O','0'):
        mid=254 if c=='o' else 350
        # Separate radii keep the horizontal contrast of these rings.
        h=(265 if c=='o' else 362)-inset
        if j:h-=130-2*inset
        return lambda p:p+1j*inset*(p.imag-mid)/h
    mid=254 if base.islower() else 350
    if correction:
        # The original acute-corner correction expands the drawing anew.
        # Measure the residual at the top rather than applying it twice.
        inset*=1+correction/350
    def transform(p):
        p=corrected(p)
        dy=p.imag-mid
        if c in ('a','s','e','S','E','F','H','B','R','P','D'):
            # Leave the centre stroke alone, including both edges of the
            # crossbar. Transition through the white space of the counter.
            distance=max(0,abs(dy)-(75 if mid<300 else 90))
            step=math.copysign(min(1,distance/(69 if mid<300 else 105)),dy)
        else:
            step=min(1,max(-1,dy/(mid-162 if mid>300 else 124)))
        result=p+1j*inset*step
        if c in ('E','F','T') and w==800 and 540<result.imag<541:
            # Keep 33 grid rows clear above even the flat top of z.
            result+=1j
        if not j and c=='A' and abs(result.imag-700)<.3:return complex(p.real,700)
        if not j and c=='V' and abs(result.imag)<.3:return complex(p.real,0)
        return result
    return transform

def aligned(c,j,w,angle,nodes,delta,slopes,correction):
    place=projection(c,j,w,correction)
    if not (c[0].isalnum() and c[0]!='Q'):return place
    mapped=list(map(place,nodes))
    count=len(nodes)
    changed={}
    for i in list(slopes)+([2] if c=='y' else []):
        k=(i+1)%count
        if abs(nodes[k].imag-nodes[i].imag)>abs(nodes[k].real-nodes[i].real):
            # Keep the inclination of a side cut on a rebalanced crossbar.
            if c in ('E','F','T') and w==800:
                for ix in (i,k):
                    if 541<mapped[ix].imag<542:
                        changed[nodes[ix]+delta[ix]]=mapped[ix]+delta[ix]-slopes[i]
            continue
        top=nodes[i].imag>300
        if top:
            level=700 if not c[0].islower() else 747 if nodes[i].imag>700 else 659 if c=='t' else 508
        else:
            level=-211 if nodes[i].imag < -100 else 0
        target=level+(1 if top else -1)*overshoot(c,angle)
        if c=='k' and i==7:
            target-={600:3,800:5}.get(w,0)*min(angle/24,1)
        # Intersect the new end face with both sides of the stroke.
        # This slides the end along the diagonal, preserving its width.
        slope=slopes.get(i,0)
        p,q=mapped[i],mapped[k]
        lead=(p.real>q.real)==(slope>0) if top else (p.real>q.real)!=(slope>0)
        first,other=(i,k) if lead else (k,i)
        def cross(a,b,origin,m):
            direction=b-a
            return a+direction*((origin.imag-a.imag+m*(a.real-origin.real))/(direction.imag-m*direction.real))
        flank={i:mapped[i-1],k:mapped[(k+1)%count]}
        tip=cross(mapped[first],flank[first],complex(0,target),0)
        heel=cross(mapped[other],flank[other],tip,slope)
        changed[nodes[first]+delta[first]]=tip
        changed[nodes[other]+delta[other]]=heel
    return lambda z:changed[z] if z in changed else place(z)

def flow(c,place,point,ctrl):
    """Move the original anchors, then interpolate the displacement on
    an entire curve, before fitting quadratic splines. No internal breaks
    in slope. Keep inclined tangents parallel at shared joins."""
    if c[0] in 'nhmubpdqgoO0&':return lambda t:place(point(t))
    a,b=point(0),point(1)
    da,db=place(a)-a,place(b)-b
    if abs(db-da)<1.e-7:return lambda t:point(t)+da
    if abs(b.imag-a.imag)<1:slope=0j
    else:slope=(db-da)/(b.imag-a.imag)
    # At a vertical tangent allow the handle to grow with the radius.
    # Keep inclined joins free of any change in tangent angle.
    def extend(v):
        return v.imag*slope*(len(ctrl)-1) if abs(v.real)<.02 else 0j
    h=extend(ctrl[1]-ctrl[0])
    k=extend(ctrl[-1]-ctrl[-2])
    def adjusted(t):
        u=1-t
        return point(t)+da+(db-da)*t*t*(3-2*t)+u*t*(h*u-k*t)
    return adjusted
