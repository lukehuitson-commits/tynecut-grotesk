"""Tynecut sharp s. Coordinate design in thousandths of an em, with 8x precision."""
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.roundTools import otRound


def draw(c, w, angle, px, get):
    """Round lowercase and angular capital with an open lower bowl."""
    cap = c == 'ẞ'
    # H/h provide the mitred stem endpoints at this weight and cut.
    # Use their measured thickness to interpolate the width and counter shape.
    stem, _ = get('H' if cap else 'h')
    l, y = (v / 8 for v in stem.coordinates[0])
    i, _ = (v / 8 for v in stem.coordinates[2])
    tip = stem.coordinates[-1][1] / 8
    t = i - l
    k = (t - 70.75) / (159.5 - 70.75)
    small = (20 - px) / 10
    bowl, width = get('B' if cap else 'b')
    pad = (width - max(x for x, _ in bowl.coordinates)) / 8
    r = l + ((556 + k*92) if cap else (440 + k*112))
    thick = t * (0.93 - 0.06*small)
    pen = TTGlyphPen(None)
    pos = 0j

    def u(z):
        return tuple(otRound(8*v) for v in z)
    def move(x, yy):
        nonlocal pos
        pos = complex(x, yy)
        pen.moveTo(u((x,yy)))
    def line(x, yy):
        nonlocal pos
        pos = complex(x, yy)
        pen.lineTo(u((x,yy)))
    def curve(a,b,d,e,x,yy):
        # Six quadratics per cubic keep the point order identical at every master.
        nonlocal pos
        p,q,s,z = pos, complex(a,b), complex(d,e), complex(x,yy)
        def point(h):
            j = 1-h
            return j**3*p + 3*j*j*h*q + 3*j*h*h*s + h**3*z
        for j in range(6):
            end = point((j+1)/6)
            off = 2*point((j+0.5)/6) - (pos+end)/2
            pen.qCurveTo(u((off.real, off.imag)), u((end.real,end.imag)))
            pos = end

    move(l,y)
    if cap:
        # Dresden form with an angular right shoulder, distinct in all-caps words.
        a = l + 244 + 42*k
        h = 475 - 22*k
        line(l,h)
        curve(l,607,a-151,700,a,700)
        line(r-30,700)
        line(r-30,700-thick*.89)
        line(r-195,410)
        curve(r-81,399,r,311,r,206)
    else:
        # The lowercase arch overshoots the ascender by eleven units.
        a = l + 196 + k*54
        h = 553-17*k
        b = r-43
        line(l,h)
        curve(l,676,a-111-k*35,758,a,758)
        curve(a+118+k*25,758,b,674,b,570-16*k)
        curve(b,487-k*6,b-46+k*6,432,b-98+k*20,400)
        curve(r-47,373,r,294,r,198)
    # The lower opening and teardrop space beside the stem stay open in Black.
    mid = 206 if cap else 198
    bx = r - (226 if cap else 210) - k*23
    end = i + 60 - 10*k + 8*small
    curve(r,72,bx+134,-10,bx,-10)
    curve(bx-48,-10,end+33,-3,end,16 if cap else 11)
    line(end,(16 if cap else 11)+thick)
    curve(end+32,thick-2,bx-48,thick-10,bx,thick-10)
    curve(bx+83-28*k,thick-10,r-t,mid-77+43*k,r-t,mid)
    if cap:
        neck = r - 195 - t*(1.18 + .14*k)
        curve(r-t,284-28*k,neck+110+28*k,341-51*k+8*small,neck,341-51*k+8*small)
        line(neck,410)
        line(r-30-t*(1.22+.18*k),700-thick)
        line(a,700-thick)
        curve(a-101+33*k,700-thick,i,h+92-20*k,i,h)
    else:
        neck = i + 63 - 17*k + 6*small
        curve(r-t,287-26*k,neck+141-19*k,347-40*k+6*small,neck,347-40*k+6*small)
        line(neck,414+28*k-6*small)
        curve(neck+111-26*k,414+28*k-6*small,b-t,493+6*k,b-t,566-14*k)
        curve(b-t,641-50*k,a+71-22*k,758-thick,a,758-thick)
        curve(a-78+25*k,758-thick,i,631-49*k,i,h)
    line(i,tip)
    pen.closePath()
    return pen.glyph(), otRound(8*(r+pad))
