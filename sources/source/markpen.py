"""Emit compatible outlines for the auxiliary punctuation and symbols."""
def plot(pen, design, cubic=False):
    from Tynecut import edges, bowl_spline
    advance, paths, holes = design
    def xy(p):return round(8*p.real),round(8*p.imag)
    for i,path in enumerate(paths):
        L=edges(path)
        spans=[(a,*(complex(*h) for h in v),b) for a,b,v in L]
        ccw=sum((a.conjugate()*b).imag for a,b,v in L)>0
        if ccw!=(i in holes):
            spans=[s[::-1] for s in spans[::-1]]
        pen.moveTo(xy(spans[0][0]))
        for span in spans:
            if len(span)==2:pen.lineTo(xy(span[-1]))
            elif len(span)==3:pen.qCurveTo(*map(xy,span[1:]))
            elif cubic:pen.curveTo(*map(xy,span[1:]))
            else:pen.qCurveTo(*map(xy,bowl_spline(span)))
        pen.closePath()
    return round(advance*8)
