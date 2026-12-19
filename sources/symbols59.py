"""Optical adjustments for horizontal marks and the Return ampersand."""
from fontTools.pens.ttGlyphPen import TTGlyphPen
import loops

def adjust(c,g,weight,angle,edition):
    p=g.coordinates
    if c=='&':
        pen=TTGlyphPen(None)
        loops.plot(pen,{300:200,400:400,700:600,900:800}[weight],angle,shrink=.10)
        tiny=pen.glyph()
        assert g.endPtsOfContours==tiny.endPtsOfContours and g.flags==tiny.flags
        g.coordinates=tiny.coordinates
    elif c in '-–—_=':
        for a in range(0,len(p),4):
            dy=round((p[a+1][1]-p[a][1])*.05)
            for j in range(4):
                x,y=p[a+j]
                p[a+j]=x,y+(dy if j in (0,3) else -dy)
    elif c=='+':
        for i,j in ((1,4),(2,3),(10,7),(9,8)):
            a,b=p[i],p[j]
            dx,dy=[round((t-s)*.05) for s,t in zip(a,b)]
            p[i]=a[0]+dx,a[1]+dy
            p[j]=b[0]-dx,b[1]-dy
    elif c in '[]':
        for i,j in ([(2,3),(1,4),(0,5),(7,6)] if c=='[' else [(1,2),(0,3),(7,4),(6,5)]):
            a,b=p[i],p[j]
            p[j]=b[0] if abs(i-j)!=1 else round(.9*b[0]+.1*a[0]),round(.9*b[1]+.1*a[1])
    elif c=='#':
        lower,upper=p[1][1],p[5][1]
        dy=round(.05*(p[3][1]-lower))
        levels={lower:dy,upper:dy,p[3][1]:-dy,p[7][1]:-dy}
        for i,(x,y) in enumerate(list(p)):
            if y in levels:
                shift=levels[y]
                p[i]=(x if i in (2,3,6,7,16,17,20,21) else x+round(shift*.208),y+shift)
