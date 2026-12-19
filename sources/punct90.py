"""Inverted punctuation, angle quotes and low quotation marks in 8000/em."""

CHARS='¡¿«»‹›‚„'
ANGULAR='¡¿‚„'
X_HEIGHT=4064

def _angles(c,m,pen):
    # Intersect the two outer diagonals on the optical centreline.
    # Preserve the horizontal arm ends, the inner vertex and the advance.
    xs,ys=zip(*m.glyph('-').coordinates)
    bar=max(ys)-min(ys)
    small=max(0,min(1,(15-m.opsz)/4.5))
    slope=.69
    half=1160+.34*bar+48*small
    end=1.16*bar+28*small
    tip=-slope*.23*end
    shoulder=tip+slope*half
    span=shoulder+end
    inside=tip+end
    # Keep ink separation between nested diagonals at small sizes.
    pitch=end+558+136*small
    pad=460-.068*bar+90*small
    count=2 if c in '«»' else 1
    skew=.90*m.lean
    left=((tip,0),(shoulder,half),(span,half),
          (inside,0),(span,-half),(shoulder,-half))
    # Rotate rather than reflect to preserve clockwise contours.
    right=c in '›»'
    for j in range(count):
        for i,(x,y) in enumerate(left):
            if right:x,y=span-x,-y
            pt=(pad+j*pitch+x+skew*y,X_HEIGHT/2+y)
            if i:pen.lineTo(pt)
            else:pen.moveTo(pt)
        pen.closePath()
    return round(2*pad+span+(count-1)*pitch)

def draw(c,m,pen):
    if c in '¡¿':
        # Half-turn about the x-height centre also preserves italic lean.
        src='!' if c=='¡' else '?'
        width=m.width(src)
        m.copy(pen,src,xx=-1,yy=-1,dx=width,dy=X_HEIGHT)
        return width
    if c in '‚„':
        # Match the head to the comma and retain the small-size quote
        # drawings, including the pair pitch, mitre and circular heads.
        src='’' if c=='‚' else '”'
        top=lambda char:max(y for x,y in m.glyph(char).coordinates)
        shift=top(',')-top(src)
        m.copy(pen,src,dx=m.lean*shift,dy=shift)
        return m.width(src)
    if c in '«»‹›':return _angles(c,m,pen)
    raise KeyError(c)
