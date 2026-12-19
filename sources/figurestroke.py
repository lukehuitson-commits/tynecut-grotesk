"""Tynecut 10 px optical master. Keep display figure extents, advance,
terminal angles and outer bowls. Coordinates refer to the compiled TrueType
contours in Tynecut.master. Pole corrections are in actual master units.
"""

_COUNTS = (72, 18, 77, 113, 14, 79, 109, 29, 144, 109)


def adjust(c, glyph, weight, angle, edition):
    """Open the inner arcs and thin crossbars by 10% at the small end."""
    if c not in '0123456789':
        return
    pts = glyph.coordinates
    assert len(pts) == _COUNTS[int(c)], (c, len(pts))
    xs, ys = zip(*pts)

    def move(i, dy, dx=0):
        pts[i] = xs[i] + round(dx), ys[i] + round(dy)

    def slide(i, j, dy):
        # Intersect the changed horizontal with the original edge or tangent.
        move(i, dy, (xs[i]-xs[j]) * dy / (ys[i]-ys[j]))

    def inner(first, last, a, b, da, db):
        # An affine map over a complete inner bowl keeps the side tangencies
        # and every implied quadratic join intact, even across the seam.
        scale = (db-da) / (ys[b]-ys[a])
        for i in range(first, last+1):
            move(i, da + (ys[i]-ys[a])*scale)

    def shoulder(first, peak, last, change):
        # Fade the correction into a stationary opening. The derivative of
        # the offset at the apex vanishes on both sides, retaining curvature.
        for i in range(first+1, last):
            anchor = first if i < peak else last
            t = (ys[peak]-ys[i]) / (ys[peak]-ys[anchor])
            move(i, change * (1-t*t))

    def open_bowl(first, last, a, b, da, db):
        # Affine between poles. On the short arm to the open end, subtract
        # a quadratic correction so the pole keeps the same curvature and
        # the terminal stays put.
        inner(a, b, a, b, da, db)
        slope = (db-da)/(ys[b]-ys[a])
        for end, pole, delta in ((first, a, da), (last, b, db)):
            if end == pole:
                continue
            span = ys[end]-ys[pole]
            for i in range(min(end, pole)+1, max(end, pole)):
                t = (ys[i]-ys[pole])/span
                move(i, delta + slope*span*t - (delta+slope*span)*t*t)

    def tenth(a, b):
        return round((ys[a]-ys[b])/10)

    if c == '0':
        inner(36, 71, 36, 54, tenth(0, 36), tenth(18, 54))

    elif c == '1':
        # The short left-facing flag is horizontal on its underside only.
        for i in (1, 2):
            move(i, tenth(3, 2))

    elif c == '2':
        shoulder(19, 28, 37, tenth(47, 28))
        d = tenth(76, 75)
        slide(74, 73, d)
        slide(75, 76, d)

    elif c in '38':
        # Three and eight share the same waist and outer stroke depths.
        if c == '8':
            half = round((ys[108]-ys[90])/20)
            inner(72, 107, 72, 90, tenth(0, 72), half)
            inner(108, 143, 108, 126, -half, tenth(36, 126))
        else:
            half = round((ys[40]-ys[37])/20)
            open_bowl(10, 37, 19, 37, tenth(0, 19), half)
            open_bowl(40, 67, 40, 58, -half, tenth(77, 58))
            slide(38, 39, half)
            slide(39, 38, -half)

    elif c == '4':
        # Symmetric bar reduction. Keep its rightmost tip, and extend the
        # sloping edge of the triangular aperture on the same line.
        half = round((ys[6]-ys[1])/20)
        for i in (1, 2, 8, 9):
            move(i, half)
        for i in (6, 12):
            move(i, -half)
        slide(11, 13, -half)
        move(7, -half, (xs[8]-xs[7])*2*half/(ys[7]-ys[8]))

    elif c == '5':
        open_bowl(10, 46, 19, 37, tenth(0, 19), tenth(61, 37))
        d = tenth(49, 50)
        # Move the outer corner along the cap line to keep the right tip.
        move(49, 0, (xs[50]-xs[49])*d/(ys[49]-ys[50]))
        move(50, d)
        slide(51, 52, d)

    elif c in '69':
        # The nine is the six rotated through 180 degrees. Signed distances
        # keep both hook and counter corrections exactly rotational.
        shoulder(28, 37, 46, tenth(18, 37))
        inner(73, 108, 73, 91, tenth(0, 73), tenth(55, 91))

    elif c == '7':
        d = tenth(14, 13)
        slide(12, 11, d)
        slide(13, 14, d)
