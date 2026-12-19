"""Tynecut Grotesk. Numeral drawings, optical contrast and small punctuation."""
def oval(cx,cy,rx,ry):
    dx,dy=rx*.552285,ry*.552285
    return (f'M{cx} {cy-ry} C{cx+dx} {cy-ry} {cx+rx} {cy-dy} {cx+rx} {cy} '
            f'S{cx+dx} {cy+ry} {cx} {cy+ry} S{cx-rx} {cy+dy} {cx-rx} {cy} '
            f'S{cx-dx} {cy-ry} {cx} {cy-ry}Z')

import roundfig

def paths(c,w):
    if c in roundfig.digits:return roundfig.paths(c,w)
    # The four masters share the same skeleton and control-point order.
    # Dedicated widths for the verticals, arches and crowded inner bars.
    v,h,m={200:(72,67,63),400:(103,94,89),600:(135,122,115),800:(166,150,140)}[w]
    r=(600-w)*.074
    top,bottom,cap=712-r,r-12,700-r
    if c=='1':
        x,y=232-v/2,232+v/2
        return (f'M{x} {r} H{y} V{cap} H{x+22} Q{x-18} {610-r} {r} {598-r} V{598-r-m} H{x}',)
    if c=='4':
        lo,hi=198-m/2,198+m/2
        a,b=402-v/2,402+v/2
        start=a-.33*v
        knee=lo+m*.9
        x=r+(hi-knee)*(start-r)/(cap-knee)+m*1.27
        y=hi+(a-x)*(cap-knee)/(start-r)
        return (f'M{a} {r} H{b} V{lo} H{573-r} V{hi} H{b} V{cap} H{start} L{r} {knee} V{lo} H{a}',
                f'M{x} {hi} L{a} {y} V{hi}Z')
    if c=='7':
        a,b=194-v/2,194+v/2
        return (f'M{a} {r} H{b} Q{b+13} 307 {507-r} {591-r*.82} V{cap} H{r} V{cap-h} H{507-r-v*1.145+r*.51} Q{a+22-r*.59} 299 {a} {r}',)
    if c=='%':
        # Both rings and the slash take a single normal width. The slash
        # needs a wider horizontal footprint to retain it on the diagonal.
        from math import hypot
        x,outer,stroke={200:(134,134,49),400:(139,142,68),
                        600:(144,151,87),800:(149,160,104)}[w]
        inner=outer-stroke
        y=712-outer
        half=stroke*.5*hypot(1,384/700)
        return (oval(x,y,outer,outer),oval(x,y,inner,inner),
                oval(734-x,700-y,outer,outer),oval(734-x,700-y,inner,inner),
                f'M{175-half} 0 H{175+half} L{559+half} 700 H{559-half}Z')
    return None

def revise(c,j,L,w,nodes):
    # Small signs have narrower source strokes. Compensate locally
    # before the end cuts are applied so the angle stays independent.
    t={200:1,400:.47,600:0,800:0}[w]
    if not t:
        return
    if c in "-–—_=":
        for i,(a,_,_) in enumerate(L):
            nodes[i]+=1j*t*(10 if i in [2,3] else -10)
    elif c in "#*+‘’“”'\"/":
        amount={'#':.68,'*':.71,'+':.85,'/':.85}.get(c,.78)
        for i,(a,_,_) in enumerate(L):
            nodes[i]+=(a-nodes[i])*(1-amount)*t
    elif c=='£':
        for i in (4,5,14,15):nodes[i]-=8j*t
        for i in (6,7,12,13):nodes[i]+=8j*t
        for i in (2,3):nodes[i]+=5j*t
        nodes[8]-=5j*t
    elif c=='!' and j==1:
        nodes[0]-=6*t
        nodes[1]+=6*t
        nodes[2]-=7*t
        nodes[3]+=7*t
    elif c=='?' and j==1:
        nodes[7]-=8j*t
        nodes[8]+=9*t
    elif c in ',;':
        for i,(a,_,_) in enumerate(L):
            nodes[i]+=(a-nodes[i])*.15*t

# Optical corrections indexed by glyph, contour and curve, in 1/1000 em.
# Each row is Light, Regular, Bold, Black. The values adjust the lengths
# of the initial and final handles, keeping their tangent directions.
_sides = {
    ('?',1,3): ((-20,-10),(-18,-10),(-12,-8),(-8,-6)),
}
def smooth_arcs(c,j,L,w):
    if c!='?':return
    for i,(a,b,v) in enumerate(L):
        amounts=_sides.get((c,j,i))
        if not amounts:continue
        x,y=complex(*v[0]),complex(*v[-1])
        # Elevate quadratics without changing the number of output points.
        if len(v)==1:x,y=a+(x-a)*2/3,b+(y-b)*2/3
        dx,dy=amounts[w//200-1]
        x+=dx*(x-a)/abs(x-a)
        y+=dy*(y-b)/abs(y-b)
        L[i][2]=((x.real,x.imag),(y.real,y.imag))
