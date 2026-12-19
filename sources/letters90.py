"""Eight crossed letters and thorns, drawn on the live Grotesk alphabet."""
from math import radians,tan,hypot

CHARS='ÐðÞþĐđĦħ'

def _nodes(g):
    return [(x,y,k&1) for (x,y),k in zip(g.coordinates,g.flags)]

def _path(pen,pts,dx=0):
    # Preserve implicit midpoints on the bowl splines.
    x,y,k=pts[0]
    assert k
    pen.moveTo((x+dx,y))
    q=[]
    for x,y,k in pts[1:]:
        if not k:
            q.append((x+dx,y))
        elif q:
            pen.qCurveTo(*q,(x+dx,y))
            q=[]
        else:
            pen.lineTo((x+dx,y))
    if q:pen.qCurveTo(*q,(pts[0][0]+dx,pts[0][1]))
    pen.closePath()

def _at(a,y,m):
    return (a[0]+m.lean*(y-a[1]),y,1)

def _bar(a,mid,thick,reach,m):
    # Traverse the outer end of each crossbar in contour order.
    s=1 if reach>0 else -1
    u=_at(a,mid+s*thick/2,m)
    v=_at(a,mid-s*thick/2,m)
    centre=_at(a,mid,m)[0]+reach
    shift=s*thick*tan(radians(m.angle))/2
    return [u,(centre-shift,u[1],1),(centre+shift,v[1],1),v]

def _thorn(c,m,pen):
    if c=='þ':
        p=_nodes(m.glyph('p'))
        b=_nodes(m.glyph('b'))
        # The lower stem has its own spacing. Keep that shift on the ascender.
        dx=p[3][0]-b[14][0]
        p[1:3]=[(x+dx,y,1) for x,y,k in b[12:14]]
        _path(pen,p[:41])
        _path(pen,p[41:])
        return m.width('p')
    p=_nodes(m.glyph('P'))
    h=_nodes(m.glyph('H'))
    drop=(p[2][1]+p[26][1])/2-2856
    bowl=[(x-m.lean*drop,y-drop,k) for x,y,k in p]
    # Use H's cut heights, pinned to the P stem rather than H's sidebearing.
    crown=[_at(a,b[1],m) for a,b in zip([p[1],p[27]],h[1:3])]
    _path(pen,[p[0]]+crown+[_at(p[27],bowl[2][1],m)]+bowl[2:28]+[p[28]])
    _path(pen,bowl[29:])
    return m.width('P')

def _crossed(c,m,pen):
    parent={'Ð':'D','Đ':'D','đ':'d','Ħ':'H','ħ':'h'}[c]
    p=_nodes(m.glyph(parent))
    stem=m.glyph('t').coordinates
    sw=stem[19][0]-stem[16][0]
    if parent=='D':
        # The same conventional D stroke serves both Icelandic and Croatian.
        t=.79*sw
        x=472+.23*sw
        dx=x-138
        _path(pen,[p[0]]+_bar(p[0],2800,t,-x,m)+p[1:27],dx)
        _path(pen,p[27:]+_bar(p[53],2800,t,1240-.12*sw,m),dx)
        return m.width(parent)+dx
    # The upper strokes live in the available space above each shoulder.
    # At the full cut the bottom of the mitre limits their thickness.
    cap=parent=='H'
    top=p[28 if parent=='d' else 1][1]
    bottom=p[15][1] if cap else 4152
    mid=(top+bottom)/2
    t=min(.78*sw,.55*(top-bottom))
    x=434+.17*sw
    dx=x-175
    if cap:
        # Both tips project into the high crossbars of t and f. Allow for
        # that extra projection as the mitre and the weight increase.
        dx+=224*max(0,min(1,(sw-710)/566))*m.angle/28
        # Wrap the whole upper counter into one closed contour. The arch
        # beneath it is the exact standard Camber drawing.
        upper,lower=mid+t/2,mid-t/2
        left=_bar(p[1],mid,t,-x,m)
        right=_bar(p[29],mid,t,x,m)
        _path(pen,[p[0]]+left+p[1:3]+[_at(p[2],upper,m),_at(p[28],upper,m)]+p[28:30]+right+p[30:],dx)
        _path(pen,p[3:28]+[_at(p[28],lower,m),_at(p[2],lower,m)],dx)
        return m.width(parent)+2*dx
    if parent=='d':
        _path(pen,p[:28]+_bar(p[28],mid,t,-854,m)+p[28:30]+_bar(p[29],mid,t,x,m)+p[30:41])
        _path(pen,p[41:])
    else:
        _path(pen,[p[0]]+_bar(p[1],mid,t,-x,m)+p[1:3]+_bar(p[2],mid,t,854,m)+p[3:],dx)
    return m.width(parent)+dx

def _eth(m,pen):
    # Retain o's rounded base and counter. Its right edge continues
    # upward into a swept ascender, with a single continuous outline
    # around the diagonal rather than a second overlapping stroke.
    p=_nodes(m.glyph('o'))
    lean=.67*m.lean
    def point(x,y,k=1):return (x+lean*(y-2032),y,k)
    def oval(a):
        x,y,k=a
        return point(x-lean*(y-2032),y-(y+88)*.078,k)
    x0=p[12][0];x1=p[36][0]
    centre=(x0+x1)*.5
    r=(x1-x0)*.5
    sw=x1-p[61][0]
    cy=oval(p[36])[1]
    ex=centre-.43*r
    ty=6088
    def rim(t,inside):
        x=x1+(ex-x1)*t*t
        y=cy+(4400-cy)*2*t+(ty+cy-8800)*t*t
        if inside:
            a=(ex-x1)*t
            b=4400-cy+(ty+cy-8800)*t
            d=sw*(1-.08*t)/hypot(a,b)
            x-=b*d
            y+=a*d
        return x,y
    def cut(inside,level,slope):
        a,b=0,1
        for _ in range(22):
            t=(a+b)/2
            x,y=rim(t,inside)
            if y<level+slope*(x-centre):a=t
            else:b=t
        return (a+b)/2
    body=[oval(a) for a in p[:25]]
    # Pull the crown away from the heavy inward sweep. This opens the
    # notch while keeping the lower bowl and the counter centred on o.
    ink=max(0,min(1,(sw-580)/690))
    offset=310*ink
    for i in range(13,25):
        x,y,k=body[i]
        u=(y-cy)/(body[24][1]-cy)
        body[i]=(x-offset*u*u*(3-2*u),y,k)
    start=cut(True,3520+56*ink,0)
    notch=rim(start,True)
    body.extend([point(centre-offset+(notch[0]-centre+offset)*.51,body[-1][1],0),point(*notch)])
    def arc(inside,t0,t1,n):
        a=t0
        for i in range(1,n+1):
            b=t0+(t1-t0)*i/n
            r0,r1,mid=rim(a,inside),rim(b,inside),rim((a+b)*.5,inside)
            q=[2*u-(v+w)*.5 for u,v,w in zip(mid,r0,r1)]
            body.extend([point(*q,0),point(*r1)])
            a=b
    slope=.385
    half=122+.192*sw
    ybar=4930-.105*sw
    lo,hi=ybar-half,ybar+half
    def end(x,level):
        return point(x,level+slope*(x-centre))
    l=centre-1420
    r=centre+1450
    arc(True,start,cut(True,lo,slope),3)
    body.extend([end(l,lo),end(l,hi)])
    t=cut(True,hi,slope)
    body.append(point(*rim(t,True)))
    arc(True,t,1,2)
    body.append(point(*rim(1,False)))
    arc(False,1,cut(False,hi,slope),2)
    body.extend([end(r,hi),end(r,lo)])
    t=cut(False,lo,slope)
    body.append(point(*rim(t,False)))
    arc(False,t,0,5)
    body.extend(oval(a) for a in p[37:48])
    _path(pen,body)
    _path(pen,[oval(a) for a in p[49:97]])
    return m.width('o')

def draw(c,m,pen):
    if c in 'Þþ':return _thorn(c,m,pen)
    if c=='ð':return _eth(m,pen)
    return _crossed(c,m,pen)
