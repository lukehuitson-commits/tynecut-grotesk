"""Tynecut OE ligatures, using the same bowl and arm masters as the alphabet."""
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.roundTools import otRound

def _at(points,t):
    # Quadrants in o and e each contain six quadratic segments.
    i=max(0,min(5,int(t)))
    u=t-i
    a,b,c=points[2*i:2*i+3]
    return tuple((1-u)**2*x + 2*u*(1-u)*y + u*u*z for x,y,z in zip(a,b,c))

def _seam(a,b):
    # Both run from an extremum towards the shared spine.
    # Intersect the two quadratic splines, allowing e's asymmetry.
    s=t=3.5
    for _ in range(9):
        x,y=_at(a,s); X,Y=_at(b,t)
        dx,dy=_at(a,s+.0001); dX,dY=_at(b,t+.0001)
        ax,ay=dx-x,dy-y
        bx,by=X-dX,Y-dY
        determinant=ax*by-ay*bx
        s+=.0001*((X-x)*by-(Y-y)*bx)/determinant
        t+=.0001*(ax*(Y-y)-ay*(X-x))/determinant
    assert 0<s<6 and 0<t<6 and abs(_at(a,s)[1]-_at(b,t)[1])<.01
    # Use a fixed number of quadratics so the intersection can cross an
    # original spline node without changing topology at heavier weights.
    def trimmed(points,end):
        out=[points[0]]
        for k in range(6):
            midpoint=_at(points,(k+.5)*end/6)
            last=_at(points,(k+1)*end/6)
            out.extend([tuple(2*m-(v+w)/2 for m,v,w in zip(midpoint,out[-1],last)),last])
        return out
    return trimmed(a,s)+trimmed(b,t)[-2::-1]

def _curves(pen,seq):
    for j in range(1,len(seq),2):
        pen.qCurveTo(seq[j],seq[j+1])

def draw(c,w,angle,px,get):
    pen=TTGlyphPen(None)
    if c=='Œ':
        # A flat cap and baseline make the reverse D bowl the appropriate
        # optical match for O here. Keep O's left bearing and all E tips.
        o,_=get('O')
        d,_=get('D'); e,advance=get('E')
        dc=d.coordinates; ec=e.coordinates
        mirror=o.coordinates[12][0]+dc[14][0]
        offset=mirror-dc[27][0]-ec[0][0]
        rev=[(mirror-x,y) for x,y in dc]
        pen.moveTo(rev[26]); _curves(pen,rev[26:1:-1])
        for x,y in ec[2:12]:pen.lineTo((x+offset,y))
        pen.closePath()
        pen.moveTo(rev[53]); pen.lineTo(rev[52])
        _curves(pen,rev[52:27:-1]); pen.lineTo(rev[27]); pen.closePath()
        return pen.glyph(),advance+offset
    if c!='œ':raise ValueError(c)
    o,_=get('o'); e,advance=get('e')
    oc=list(o.coordinates)
    width=oc[36][0]-oc[61][0]
    offset=oc[36][0]-e.coordinates[12][0]-otRound(.96*width)
    ec=[(x+offset,y) for x,y in e.coordinates]
    top=_seam(oc[24:37],ec[24:11:-1])
    bottom=_seam(ec[:13],oc[48:35:-1])
    pen.moveTo(oc[0]); _curves(pen,oc[:25])
    _curves(pen,top); _curves(pen,ec[24:37])
    pen.lineTo(ec[37]); pen.lineTo(ec[38]); _curves(pen,ec[38:63])
    pen.lineTo(ec[63]); _curves(pen,ec[63:76]); _curves(pen,bottom)
    pen.closePath()
    pen.moveTo(oc[49]); _curves(pen,oc[49:98]); pen.closePath()
    pen.moveTo(ec[76]); pen.lineTo(ec[77]); _curves(pen,ec[77:102]); pen.closePath()
    return pen.glyph(),advance+offset
