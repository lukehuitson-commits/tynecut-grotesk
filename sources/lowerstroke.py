"""Tynecut's small-size lowercase master (10 CSS px, 7.5pt).

The point numbers follow the compatible TrueType outlines from Tynecut.master.
The outer envelope stays fixed. Move inner arcs, selected crossbars and
returns towards that envelope without narrowing verticals or changing dots.
"""
def adjust(c, glyph, weight, angle, edition):
    if c not in 'abcdefghijklmnopqrstuvwxyz' or c in 'ilvwxy':
        return
    coords = glyph.coordinates
    x, y = zip(*coords)

    def shift(i, dy, dx=0):
        coords[i] = (x[i] + round(dx), y[i] + round(dy))

    def stretch(a, b, low, high, dlow, dhigh):
        # Affine on a whole counter or a monotone quarter of an arc. The
        # extremal tangents and implied Bézier midpoints stay continuous.
        scale = (dhigh - dlow) / (y[high] - y[low])
        for i in range(a, b+1):
            shift(i, dlow + (y[i] - y[low]) * scale)

    def sweep(a, b, da, db):
        # Smooth the displacement into each end of a rising or falling
        # spine, fixing the slope where the next segment starts.
        for i in range(a, b+1):
            u = (x[i] - x[a]) / (x[b] - x[a])
            shift(i, da + (db-da) * u*u*(3-2*u))

    if c=='k':
        # Local relief at the three-way join. The small master is strongest
        # in the two lightest weights. Keep the upright and its cut intact.
        assert glyph.endPtsOfContours==[11]
        rate = {300:.10,400:.085,700:.05,900:.025}[weight]
        d = (x[2]-x[1])*rate
        # Open the two wedges along the inside edge of the upright.
        shift(3,-.60*d)
        shift(10,d)
        # Bring the outside fork in. A small lift on the underside opens
        # the valley without changing the angle of the descending leg much.
        shift(6,0,-d)
        shift(9,.24*d)
        # Slide the heels along their original end cuts. Anchor the tips
        # at the x-height and baseline, including the mitred overshoots.
        for heel,tip in ((5,4),(7,8)):
            shift(heel,(y[tip]-y[heel])*.75*rate,(x[tip]-x[heel])*.75*rate)
    elif c in 'obpdqg':
        # Match all four quadrants and keep the corners next to the stem
        # unaltered. b/d have ascenders, p/q descenders, g a shorter bowl.
        first = glyph.endPtsOfContours[0]+1
        last = glyph.endPtsOfContours[1]
        peak = (first + last)//2
        low, high = (50, 74) if c=='g' else {
            'o': (0,24), 'b': (0,23), 'p': (30,12),
            'd': (0,18), 'q': (11,29)
        }[c]
        stretch(first,last,first,peak,(y[low]-y[first])*.1,(y[high]-y[peak])*.1)
        if c=='g':
            drop = (y[0]-y[25])*.1
            stretch(13,25,13,25,0,drop)
            stretch(25,37,25,37,drop,0)
    elif c in 'hnmu':
        # Each inside arch spans two quadrants. The u is a rotated n.
        arcs = [(54,39),(81,15)] if c=='m' else [(30,15)]
        for start, crest in arcs:
            peak = start+12
            stretch(start,start+24,start,peak,0,(y[crest]-y[peak])*.1)
    elif c == 'c':
        # Keep both open terminals on their original shared alignment.
        rise, drop = .1*(y[24]-y[49]), .1*(y[0]-y[73])
        stretch(37,49,37,49,0,rise)
        stretch(49,73,49,73,rise,drop)
        stretch(73,85,73,85,drop,0)
    elif c == 'e':
        # Split the change evenly across the two edges of the crossbar.
        half = (y[76]-y[37])*.05
        drop, rise = .1*(y[0]-y[50]), .1*(y[24]-y[89])
        shift(37,half)
        stretch(38,50,38,50,half,drop)
        stretch(50,62,50,62,drop,0)
        stretch(76,101,76,89,-half,rise)
    elif c == 'a':
        # The waist rises to the right. Translate its two edges without
        # changing their angles, and blend back through the left bowl.
        rise, drop = .1*(y[63]-y[38]), .1*(y[0]-y[91])
        slope = (y[25]-y[24])/(x[25]-x[24])
        half = .05*(y[25]-y[104]+slope*(x[104]-x[25]))
        sweep(12,24,0,-half)
        shift(25,-half)
        stretch(26,38,26,38,0,rise)
        stretch(38,50,38,50,rise,0)
        stretch(91,103,91,103,drop,0)
        shift(104,half)
        sweep(105,117,half,0)
        stretch(117,129,117,129,0,drop)
    elif c == 's':
        rise, drop = .1*(y[73]-y[98]), .1*(y[0]-y[25])
        stretch(13,25,13,25,0,drop)
        stretch(25,37,25,37,drop,0)
        stretch(86,98,86,98,0,rise)
        stretch(98,110,98,110,rise,0)
        slope = (y[50]-y[48])/(x[50]-x[48])
        half = .05*(y[122]-y[49]-slope*(x[122]-x[49]))
        for i, delta in ((49,half),(122,-half)):
            sweep(i-12,i,0,delta)
            sweep(i,i+12,delta,0)
    elif c in 'ft':
        # Fixed x-height and outermost tips. Re-intersect the mitred
        # cuts with the revised bar so both the widths and angles hold.
        a,b = (1,33) if c=='f' else (13,19)
        lift = .1*(y[a+2]-y[a])
        shift(a,lift)
        shift(a+1,lift,.1*(x[a+2]-x[a+1]))
        shift(b+1,0,.1*(x[b+2]-x[b+1]))
        shift(b+2,lift)
        shift(b+3,lift)
        if c=='f':
            stretch(19,32,20,32,.1*(y[18]-y[19]),0)
        else:
            stretch(23,36,23,35,0,.1*(y[37]-y[36]))
    elif c=='j':
        stretch(2,15,2,15,.1*(y[1]-y[2]),0)
    elif c=='r':
        stretch(16,29,16,29,.1*(y[15]-y[16]),0)
    elif c=='z':
        for join,tip,outer,base in ((2,3,4,1),(7,8,9,6)):
            dy = .1*(y[outer]-y[tip])
            shift(tip,dy,.1*(x[outer]-x[tip]))
            shift(join,dy,dy*(x[join]-x[base])/(y[join]-y[base]))

def diagonals(c, glyph, weight):
    """Relieve converging diagonals at 10px. The opsz model tapers this
    to zero by 20px. Apply after the horizontal bar adjustment to z."""
    pts = glyph.coordinates
    assert glyph.endPtsOfContours == [dict(v=6, w=12, x=11, z=9)[c]]
    x, y = zip(*pts)
    strength = {300:1, 400:.78, 700:.46, 900:.26}[weight]

    def move(i, dx=0, dy=0):
        pts[i] = (x[i]+round(dx*strength), y[i]+round(dy*strength))

    if c == 'v':
        # Deepen the inside vee and narrow the baseline flat evenly.
        # Neither terminal changes, including its original mitred cut.
        move(3, dy=-.12*(y[3]-y[0]))
        inset=.018*(x[6]-x[0])
        move(0, inset)
        move(6, -inset)
    elif c == 'w':
        # Open the two valleys and let the opening under the middle peak
        # rise to meet them. Keep each inner diagonal close to parallel.
        drop=.105*(y[3]-y[0])
        move(3, dy=-drop)
        move(6, dy=-drop)
        move(11, dy=.095*(y[4]-y[11]))
        inset=.018*(x[12]-x[0])
        move(0, inset)
        move(9, -inset)
    elif c == 'x':
        # Draw all four inside corners towards the crossing. Keep its
        # location and the full width of each free end.
        dx=.032*(x[7]-x[1])
        dy=.032*(y[4]-y[10])
        move(1, dx)
        move(7, -dx)
        move(4, dy=-dy)
        move(10, dy=dy)
    else:
        # Open each acute corner along its bar, without changing the
        # bar thickness or cut. Use the diagonal's horizontal width.
        dx=.046*((x[5]-x[2])+(x[7]-x[0]))/2
        move(2, dx)
        move(7, -dx)
