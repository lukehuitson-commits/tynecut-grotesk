"""Balance Latin text and display joins without changing the spacing grid."""
from math import radians, tan
import numpy as np
from fontTools.misc.fixedTools import floatToFixedToFloat
from fontTools.ttLib.tables.TupleVariation import TupleVariation
import grid95
from text81 import profile, variants
from master87 import READING_OPSZ, SMALL_OPSZ, display_profile, reading_profile, weight_profile

# Fractions of the Regular-to-Light drawing difference in the small master.
# Dense junctions and stacked bowls need more relief than open shapes.
# Rounds already have a separate optical correction on the horizontal strokes.
RELIEF = {
    **dict.fromkeys('BMNR', .40),
    **dict.fromkeys('ADHKPQWXÆÐĐĦÞẞ', .34),
    **dict.fromkeys('EFGOSUVYZØŒ', .28),
    **dict.fromkeys('CIJLTŁ', .23),
    **dict.fromkeys('hmnuiıjȷħł', .23),
    **dict.fromkeys('abdgkpqrfþđ', .18),
    **dict.fromkeys('wx', .12),
    't': .22, 'l': .36, 'v': 0.,
}

# Match the original mitres on the ends of the stems. At the shoulders,
# bowls and feet keep the vertical thickness of the original text drawing.
# The dots of i and j stay at their original position and diameter.
ENDS = {
    'h': (1, 28, 55), 'n': (1, 28, 55), 'u': (1, 28, 55),
    'm': (1, 52, 79, 106), 'r': (1, 30), 'l': (1,),
    'b': (11, 12), 'd': (28, 30), 'p': (1, 40), 'q': (0, 40),
    'g': (88,), 'a': (76,),
}

def direction(name, char, light, regular, lean):
    # Compare compatible outlines at identical cuts and optical sizes.
    # Centre on the original advance and never move the phantom points.
    lo, reg = light[name], regular[name]
    a, b = lo._getGlyphInstance(), reg._getGlyphInstance()
    assert a.endPtsOfContours == b.endPtsOfContours
    shift = (lo.width - reg.width) / 2
    delta = a.coordinates - b.coordinates
    if char in 'ij':
        assert len(a.endPtsOfContours) == 2
        for i in range(1 + a.endPtsOfContours[0], len(delta)):
            delta[i] = shift, 0
    ends = (29, 30) if char == 'a' and lean else ENDS.get(char)
    row = []
    for i, (dx, dy) in enumerate(delta):
        if ends is not None and i not in ends:
            dx -= lean * dy
            dy = 0
        row.append((dx - shift, dy))
    return row + [(0, 0)] * 4

def join_relief(char, points, lean):
    # Offsets at the 2k production scale, applied before grid fitting.
    # Extend the negative spaces at acute joins without moving the feet.
    offsets = {}
    if char == 'M':
        assert points == 13
        offsets = {2: (-4, 0), 3: (0, -22), 4: (4, 0),
                   8: (0, 28), 11: (0, 28)}
    elif char == 'N':
        assert points == 10
        offsets = {2: (-4, 0), 3: (0, -22), 7: (4, 0), 8: (0, 22)}
    elif char == 'Q':
        assert points == 128
        # Narrow the stroke where it crosses the bowl. Blend the four
        # intersections along the curves and retain the projecting tip.
        for start, step, dx, dy in ((48, -1, -7, -8), (51, 1, 8, 5),
                                    (76, -1, 9, 5), (79, 1, -7, -8)):
            for j in range(8):
                factor = (1 - j / 8) ** 2
                offsets[start + step*j] = (dx*factor, dy*factor)
        offsets.update({77: (4, 5), 78: (-4, -5)})
    elif char == 'g':
        # Ease only the lower-right corner of the counter. Leave both
        # tangents at its bottom and right extrema, and the tail, intact.
        assert points == 151
        for i, delta in enumerate(((1, -2), (2, -3), (3, -4), (5, -5),
                                   (3, -3), (5, -3), (1, -1), (1, 0)), 104):
            offsets[i] = delta
    elif char in 'bdpq':
        # Open just the two corners of the counter nearest the stem.
        # Mirror the same gentle taper about the horizontal centre.
        # Keep both poles, bowl height, outside edge and mitres intact.
        assert points == 77
        pole, side = (68, -1) if char in 'bp' else (50, 1)
        for step, (dx, dy) in enumerate(((2, 2), (5, 4), (5, 5), (3, 3), (1, 1)), 3):
            offsets[pole + step] = (side*dx, side*dy)
            offsets[pole - step] = (side*dx, -side*dy)
    elif char == 'x':
        assert points == 12
        # Reduce the crossing locally, leaving the four ends alone.
        offsets = {1: (7, 0), 4: (0, -13), 7: (-7, 0), 10: (0, 13)}
    elif char == 'v':
        assert points == 7
        offsets = {0: (3, 0), 3: (0, -18), 6: (-3, 0)}
    elif char == 'w':
        # The small master scales these to 12 units at 14px.
        assert points == 13
        offsets = {3: (0, -14), 6: (0, -14), 11: (0, 14)}
    elif char == 'r':
        assert points == 31
        # Ease the shoulder into the stem. Preserve both tip tangents.
        for i in range(3, 12):
            offsets[i] = (0, -11*((12-i)/9)**2)
        for i in range(18, 28):
            offsets[i] = (-8*(1-abs(i-25)/8), 14*(1-abs(i-25)/8))
        offsets[28] = (0, 10)
        offsets[29] = (0, 8)
    elif char == 'l':
        assert points == 10
        offsets = {i: (0, -5) for i in (4, 5, 6)}
    elif char == 'f':
        assert points == 38
        offsets = {1: (2, 0), 4: (2, 0), 33: (-2, 0), 36: (-2, 0)}
    return {i: (4*(dx + lean*dy), 4*dy) for i, (dx, dy) in offsets.items()}


def ease_bar(char, glyph, row, lean, lift):
    # Move the underside of the bar up, sliding both tips along their own
    # mitres. Derive the slope from the sloped or upright master itself.
    assert len(glyph.coordinates) == 38
    left, right = (2, 35) if char == 'f' else (14, 21)
    for i, top in ((left-1, None), (left, left+1), (right, right-1), (right+1, None)):
        dx, dy = row[i]
        if top is not None:
            x, y = glyph.coordinates[i]
            tx, ty = glyph.coordinates[top]
            slope = (tx-x)/(ty-y)
        else:
            slope = lean
        row[i] = dx + 4*lift*slope, dy + 4*lift

def display_bowl(char):
    # Enlarge the inside curve on the stem side only. Blend the extra
    # clearance at either join into the vertical at mid-height. Keep
    # the original outside shape, ascender, descender and end cuts.
    if char == 'g':
        count, pole, side, up = 151, 114, 1, 1
        curve = ((6, 0), (6, 1), (8, 2), (10, 5), (13, 9), (16, 13),
                 (15, 15), (13, 16), (9, 12), (5, 7), (2, 4))
    else:
        count, pole, side, up = (77, 68, -1, -1) if char == 'b' else (77, 50, 1, 1)
        curve = ((6, 0), (6, 1), (8, 5), (13, 10), (16, 15), (13, 16),
                 (8, 11), (3, 4))
    shifts = {pole: (side * curve[0][0], 0)}
    for i, (dx, dy) in enumerate(curve[1:], 1):
        shifts[pole + i] = side * dx, up * dy
        shifts[pole - i] = side * dx, -up * dy
    return count, shifts


def display_joins(font, lean):
    # Approved 20px proof, in production units. Only the primary arched A
    # uses these counter points. Accented composites share their bases.
    a = {1: (4, 0), 2: (-4, 0), 23: (0, 19)}
    for j in range(13):
        falloff = (1 - j / 12) ** 2
        x, y = round(9 * falloff), round(-3 - 7 * falloff)
        a[24 + j], a[48 - j] = (-x, y), (x, y)
    offsets = {
        'A': (49, a),
        # Round the inside of G between the bottom pole (68) and the
        # underside of the bar (80). Both endpoints stay fixed. The first
        # handle moves horizontally, preserving the tangent at the base.
        'G': (92, {69: (4, 0), 70: (6, -1), 71: (8, -2), 72: (8, -4),
                   73: (9, -6), 74: (9, -7), 75: (8, -8), 76: (7, -8),
                   77: (6, -8), 78: (4, -6), 79: (2, -4)}),
        # Ease both edges of the lower sweep without changing the crown,
        # base thickness, mitre or the tangent at the inside corner.
        '2': (77, {1: (0, -6), 2: (0, -6), 3: (1, -6), 4: (2, -6),
                   5: (3, -6), 6: (3, -5), 7: (2, -3), 8: (1, -1),
                   67: (-2, 1), 68: (-5, 1), 69: (-8, 2), 70: (-11, 2),
                   71: (-13, 2), 72: (-14, 1), 73: (-14, 0), 74: (-14, 0)}),
        'M': (13, {2: (-9, 0), 3: (0, -37), 4: (9, 0), 8: (0, 44),
                   9: (-6, 0), 10: (6, 0), 11: (0, 44)}),
        # Keep the two diagonals at their natural angles. Restore some
        # weight in N and ease Z where the diagonal meets the bars.
        'N': (10, {2: (-4, 0), 3: (0, -17), 7: (4, 0), 8: (0, 17)}),
        'Z': (10, {1: (0, -8), 2: (6, 0), 6: (0, 8), 7: (-6, 0)}),
        'Q': (128, {i: (round(x / 4), round(y / 4))
                    for i, (x, y) in join_relief('Q', 128, 0).items()}),
        'r': (31, {i: (round(x / 4), round(y / 4))
                   for i, (x, y) in join_relief('r', 31, 0).items()}),
        'v': (7, {3: (0, -18)}),
        # Only open the three inner joins. Keep both feet and all tips.
        'w': (13, {3: (0, -22), 6: (0, -22), 11: (0, 24)}),
        'x': (12, {i: (round(x / 4), round(y / 4))
                   for i, (x, y) in join_relief('x', 12, 0).items()}),
        'p': (77, {i: (round(x / 4), round(y / 4))
                   for i, (x, y) in join_relief('p', 77, 0).items()}),
        't': (38, {}),
        'f': (38, {}),
    }
    for char in 'bdqg':
        offsets[char] = display_bowl(char)
    # The default is the display drawing. Cancel its adjustment at the
    # two text masters and by Bold. Most changes are gentler at Light.
    display = list(display_profile())
    cmap = font.getBestCmap()
    drawings = [(c, cmap[ord(c)], spec) for c, spec in offsets.items()]
    # Tabular figures are independent outlines centred in a fixed cell.
    # The superscript has its own weight compensation and fit below.
    drawings.append(('2', cmap[ord('2')] + '.tnum', offsets['2']))
    for char, name, (count, shifts) in drawings:
        coords = font['glyf'][name].coordinates
        assert len(coords) == count
        slope = lean * (.9 if char == 'A' else 1.)
        row = [(0, 0)] * (count + 4)
        for index, (dx, dy) in shifts.items():
            row[index] = (round(4 * (dx + slope * dy)), 4 * dy)
        if char in 'tf':
            # Both bars lift by eight production units. Slide the ends
            # along the changing mitre, including the lean in italic.
            def bar(cut):
                gs = font.getGlyphSet(location=dict(wght=400, TCUT=cut, opsz=16))
                points = [(0, 0)] * (count + 4)
                ease_bar(char, gs[name]._getGlyphInstance(), points, lean, 8)
                return [(round(x) if lean else 4*round(x/4), y) for x, y in points]
            row, square = bar(28), bar(0)
        # Preserve the Light display drawings of Z, v, w, x and the bowls.
        reduction = 1. if char in 'Zvwxbdpqg' else .45
        if char == '2':
            # Start with the full Regular display correction at Light.
            reduction = 0.
        if char == 'G':
            # The diagonal of the lower bowl is about 15 units heavier
            # than the base at Light, compared with 11 at Regular.
            reduction = -1 / 3
        regions = display + [(dict(zone, wght=(-1, -1, 0)), -reduction * sign)
                             for zone, sign in display if 'wght' not in zone]
        for region, scale in regions:
            def scaled(points):
                return [(round(x * scale), round(y * scale)) for x, y in points]
            delta = scaled(row)
            if char == '2' and not lean and region.get('wght') == (-1, -1, 0):
                # Keep the Light stroke near 137 units through the bend.
                # Offset the inner edge only, keeping its entry tangent
                # and the foot height. Text has a different outer curve.
                large = (-6, -19, -28, -35, -38, -36, -30, -29)
                small = (-10, -28, -44, -56, -60, -55, -48, -42)
                for i, (dx, sx) in enumerate(zip(large, small), start=67):
                    # Text supports add to the display master.
                    delta[i] = (4 * (sx - dx if 'opsz' in region else dx), 0)
            if not region:
                assert scale == 1
                for i, (x, y) in enumerate(coords):
                    dx, dy = delta[i]
                    coords[i] = x + dx, y + dy
            else:
                font['gvar'].variations[name].append(TupleVariation(region, delta))
            if char in 'tf':
                diff = [(u-x, v-y) for (u,v),(x,y) in zip(scaled(square), delta)]
                support = dict(region, TCUT=(-1, -1, 0))
                font['gvar'].variations[name].append(TupleVariation(support, diff))
        if char == '2' and not lean:
            # Smooth the inside of the heavy diagonal as it turns into
            # the foot. Blend in above Bold and cancel at text sizes.
            delta = [(0, 0)] * (count + 4)
            for index, (dx, dy) in enumerate((
                    (0, 1), (0, 2), (0, 5), (0, 7), (0, 8), (0, 9), (0, 9),
                    (2, 7), (5, 4), (8, -1), (12, -4), (14, -7), (18, -6),
                    (20, -2), (19, 0)), start=60):
                delta[index] = (4 * dx, 4 * dy)
            for zone, sign in display:
                if 'wght' not in zone:
                    support = dict(zone, wght=((700 - 350) / (900 - 350), 1, 1))
                    font['gvar'].variations[name].append(TupleVariation(
                        support, [(sign * dx, sign * dy) for dx, dy in delta]))


def refine_superior_two(font):
    # Unicode ² and sups use the same separately weighted drawing.
    # Fit the inner sweep in source units, preserving the entry tangent,
    # the bar height and the sidebearings. Italic uses the same x shifts.
    name = font.getBestCmap()[0x00B2]
    coords = font['glyf'][name].coordinates
    assert len(coords) == 77
    medium, bold = 50 / 550, 350 / 550
    # Light through Black. The last value adjusts where the curve meets
    # the thinner bar at the smallest optical size.
    rows = (
        ((-1, -1, 0), (-20, -49, -79, -102, -114, -113, -106, -104), 2),
        (None, (-16, -37, -59, -78, -91, -95, -96, -98), -4),
        ((0, medium, bold), (-9, -21, -35, -47, -60, -68, -75, -81), -9),
        ((medium, bold, 1), (5, 10, 14, 20, 19, 13, -2, -17), -27),
        ((bold, 1, 1), (13, 31, 49, 67, 76, 77, 62, 44), -40),
    )
    _, default, default_tip = rows[1]
    changes = font['gvar'].variations[name]
    for i, dx in enumerate(default, 67):
        x, y = coords[i]
        coords[i] = x + dx, y
    for weight, values, tip in rows:
        region = {}
        if weight is not None:
            region = dict(wght=weight)
            delta = [(0, 0)] * (len(coords) + 4)
            delta[67:75] = [(dx - base, 0) for dx, base in zip(values, default)]
            changes.append(TupleVariation(region, delta))
            tip -= default_tip
        delta = [(0, 0)] * (len(coords) + 4)
        delta[74] = tip, 0
        changes.append(TupleVariation(dict(region, opsz=(-1, -1, 0)), delta))


def refine_r_shoulder(font, lean):
    # The same inner curve was approved at 17px and 20px. Apply it
    # once across optical sizes, preserving the stem and tip tangents.
    name = font.getBestCmap()[ord('r')]
    coords = font['glyf'][name].coordinates
    assert len(coords) == 31
    shifts = ((0, 5), (0, 5), (0, 4), (-1, 5), (-2, 6), (-3, 7),
              (-5, 8), (-6, 9), (-7, 10), (-6, 11), (-4, 11),
              (-1, 10), (0, 7), (0, 4))
    row = [(0, 0)] * (len(coords) + 4)
    for i, (dx, dy) in enumerate(shifts, 16):
        row[i] = round(4 * (dx + lean * dy)), 4 * dy
    # Peak at Regular. Keep the original Light and Bold drawings.
    for region, sign in [*weight_profile(), ({'wght': (-1, -1, 0)}, -1)]:
        if not region:
            for i, (x, y) in enumerate(coords):
                dx, dy = row[i]
                coords[i] = x + dx, y + dy
        else:
            delta = [(sign * dx, sign * dy) for dx, dy in row]
            font['gvar'].variations[name].append(TupleVariation(region, delta))


def refine_display_joins(font, lean):
    # At 20px Light needs slightly more clearance than Regular. Move only
    # the inside of the g bowl and r shoulder. Off-curve shifts are in 2k
    # units. Average adjacent shifts at each intervening on-curve point.
    def shifts(char, light):
        if char == 'g':
            arc = ((0, 0), (4, 0), (8, 4), (4, 6), (0, 2), (0, 0)) if light else (
                   (0, 0), (2, 0), (4, 2), (2, 4), (0, 2), (0, 0))
            return {114 + side * k: (x, side * y)
                    for side in (-1, 1)
                    for k, (x, y) in zip(range(1, 12, 2), arc)}
        shoulder = ((0, 0), (-1, 2), (-3, 6), (-6, 9), (-3, 9), (0, 5)) if light else (
                    (0, 0), (0, 1), (-2, 3), (-3, 5), (-1, 5), (0, 3))
        return dict(zip(range(18, 29, 2), shoulder))

    cmap = font.getBestCmap()
    for char, count in (('g', 151), ('r', 31)):
        name = cmap[ord(char)]
        glyph = font['glyf'][name]
        assert len(glyph.coordinates) == count

        def row(light):
            offsets = shifts(char, light)
            assert all(not glyph.flags[i] & 1 for i in offsets)
            for i in range(min(offsets) + 1, max(offsets), 2):
                offsets[i] = tuple((a + b) / 2 for a, b in zip(offsets[i-1], offsets[i+1]))
            values = [(0, 0)] * (count + 4)
            for i, (x, y) in offsets.items():
                values[i] = round(4 * (x + lean * y)), round(4 * y)
            return values

        regular, light = row(False), row(True)
        difference = [(x-u, y-v) for (x,y), (u,v) in zip(light, regular)]
        for region, sign in display_profile():
            if not region:
                for i, (dx, dy) in enumerate(regular[:count]):
                    x, y = glyph.coordinates[i]
                    glyph.coordinates[i] = x + dx, y + dy
            else:
                delta = [(sign * x, sign * y) for x, y in regular]
                font['gvar'].variations[name].append(TupleVariation(region, delta))
            if 'wght' not in region:
                support = dict(region, wght=(-1, -1, 0))
                delta = [(sign * x, sign * y) for x, y in difference]
                font['gvar'].variations[name].append(TupleVariation(support, delta))


def _g_quadrant(side, pole, reach):
    """Fit six joined quadratic segments between the stem and a horizontal pole."""
    # Cubic quarter-ellipse with a little of the original join relief.
    # Convert the cubic to quadratic spline handles at the six midpoints
    # by subtracting its second derivative times (1/6)**2 / 8.
    k = 4 * (2**.5 - 1) / 3 + reach
    h, v = k + .012, k - .012
    t = np.arange(1, 12, 2) / 12
    u = 1 - t
    x = u*u*(1+2*t) + 3*h*t*t*u - ((6*h-6) + (12-18*h)*t)/288
    y = t*t*(1+2*u) + 3*v*u*u*t - ((6-12*v) + (18*v-12)*t)/288
    x[0] = y[-1] = 1
    return np.column_stack((pole[0] + x*(side[0]-pole[0]),
                            side[1] + y*(pole[1]-side[1])))


def _g_drawing(points, lean):
    """Redraw a single-storey g in upright, 2,000-unit design coordinates."""
    p = points.copy()
    p[:, 0] -= lean * p[:, 1]
    old = p.copy()
    assert p[50, 1] == 24 and p[74, 1] == 1038
    # Match the -22 overshoot of e, o and s. Extend both outlines by
    # the same amount, with a further two units of relief at each pole.
    p[38:87, 1] -= 46 * (1038 - old[38:87, 1]) / (1038 - 24)
    p[102:, 1] -= 46 * (old[126, 1] - old[102:, 1]) / (old[126, 1] - old[102, 1])
    left = np.arange(127, 150, 2)
    t = (left - 138) / 12
    p[left, 0] -= 2 * np.sin(np.pi*t)**2 + 1.5 * (1 - t*t)**2
    p[138, 0] -= 1.5
    p[left, 1] -= 2 * np.sin(np.pi*t/2)

    # Spread the stem-side curve over the whole quadrant. Keep slightly
    # more room above centre to avoid building up weight at the shoulder.
    p[114] += (4, 10)
    for sign, outside, amount in ((1, 74, 1.20), (-1, 50, 1.02)):
        pole, mid = 114 + sign*12, 114 + sign*6
        centre = np.array([old[pole, 0], old[114, 1]])
        # Normalised diagonal radius is 1 on an ellipse. The existing
        # text masters have extra clearance here, especially in Light.
        radius = (old[mid] - centre) / (old[114] - old[pole])
        excess = np.linalg.norm(radius) - 1
        p[pole, 1] += sign*2
        handles = 114 + sign*np.arange(1, 12, 2)
        p[handles] = _g_quadrant(p[114], p[pole], amount*excess)
        # Recut the outside notch with the inside curve so the rounder
        # counter does not thicken either join.
        i = np.arange(1, 13)
        p[outside + sign*i, 1] -= sign * 326 * excess * (i/12)**2

    # Horizontal tangents at all four poles, including the repeated
    # closing point of the counter. Hold the leftmost tangent vertical.
    p[49, 1] = p[51, 1] = p[50, 1]
    p[73, 1] = p[75, 1] = p[74, 1]
    p[137, 0] = p[139, 0] = p[138, 0]
    p[150] = p[102]
    p[127, 1], p[149, 1] = p[126, 1], p[102, 1]
    for start in (38, 50, 62, 74, 102, 114, 126, 138):
        i = start + np.arange(2, 12, 2)
        p[i] = (p[i-1] + p[i+1]) / 2
    p[:, 0] += lean * p[:, 1]

    # Keep the descender depth and tip width. Dip the return gently
    # in the heavier drawings to keep the space below the bowl open.
    stem = old[89, 0] - old[37, 0]
    dip = 4 + 13 * np.clip((stem - 145) / 165, 0, 1)
    p[2:12, 1] -= dip * (np.arange(2, 12)/12)**2
    p[12:27, 1] -= dip
    p[27:37, 1] -= dip * (1 - (np.arange(2, 12)/12)**2)
    return p


def align_g_bowl(font, lean):
    # The cut translates the bowl without changing its shape. Compute
    # deltas just at the existing weight and optical-size breakpoints.
    name = font.getBestCmap()[ord('g')]
    glyph = font['glyf'][name]
    assert glyph.endPtsOfContours == [101, 150]
    variations = font['gvar'].variations[name]
    # Original and newly added supports can differ by less than one
    # F2Dot14 step. Merge those knots before fitting, exactly as they
    # will be encoded in gvar, or the overlapping deltas double at 14px.
    keys = tuple(tuple(tuple(floatToFixedToFloat(x, 14) for x in tent)
                       for tent in grid95.key(v.axes)) for v in variations)
    weights, _, sizes = grid95.knots(keys)
    axes = weights, (0.,), sizes
    base = grid95.coords(font, name)
    rows = np.array([v.coordinates for v in variations]).reshape(len(keys), -1)
    drawings = grid95.field(base, keys, rows, axes)
    shifts = np.zeros_like(drawings, dtype=np.int32)
    for loc in np.ndindex(drawings.shape[:3]):
        old = drawings[loc][:-8].reshape(-1, 2)
        delta = _g_drawing(old, lean) - old
        shifts[loc][:-8] = grid95.quantize(4 * delta.ravel())
    default, terms = grid95.encode(axes, shifts)
    grid95.setpoints(glyph, (base + default)[:-8].reshape(-1, 2))
    for region, row in terms:
        variations.append(TupleVariation(region, [tuple(p) for p in row.reshape(-1, 2).tolist()]))


def refine_small_joins(font, lean):
    # Ease the inner curve at the lower right. Preserve the poles and
    # their tangents, stem widths and advances. Italic a has a round bowl.
    curves = {'u': (56, 44, [(0, -1), (1, -3), (3, -5), (5, -6), (6, -6),
                              (6, -4), (5, -2), (3, -1), (1, 0)])}
    if not lean:
        curves['a'] = (130, 93, [(0, -1), (1, -3), (3, -6), (5, -8), (7, -8),
                                 (8, -6), (7, -4), (4, -2), (1, -1)])
    for char, (count, start, shifts) in curves.items():
        name = font.getBestCmap()[ord(char)]
        assert len(font['glyf'][name].coordinates) == count
        # A smaller correction in Light. Interpolate through Regular
        # and fade away by Bold. The size correction ends at 14px.
        for size in SMALL_OPSZ:
            for region, factor in [*weight_profile(), ({'wght': (-1, -1, 0)}, -.4)]:
                row = [(0, 0)] * (count + 4)
                for i, (x, y) in enumerate(shifts, start):
                    row[i] = (4 * round(factor * (x + lean * y)), 4 * round(factor * y))
                support = dict(region, opsz=size)
                font['gvar'].variations[name].append(TupleVariation(support, row))


def refine_medium_text(font, lean):
    # The mapped weight coordinates for Regular, Medium and SemiBold.
    # Peak at 15 pt (20 CSS px) and leave 12 pt and display unchanged.
    zone = dict(wght=(0, 1490/16384, 5959/16384), opsz=READING_OPSZ)
    # Deepen the three inner corners of w without moving its ends.
    # Raise the underside of the e bar and blend into the bowl, leaving
    # the eye and the outer contour of the bowl in place.
    for char, ends, offsets in (
        ('w', [12], {3: -14, 6: -14, 11: 14}),
        ('e', [75, 101], {37: 6, 38: 6, 39: 4, 40: 3, 41: 2, 42: 1}),
    ):
        name = font.getBestCmap()[ord(char)]
        glyph = font['glyf'][name]
        assert glyph.endPtsOfContours == ends
        row = [(0, 0)] * (len(glyph.coordinates) + 4)
        for i, dy in offsets.items():
            row[i] = (4 * round(lean * dy), 4 * dy)
        font['gvar'].variations[name].append(TupleVariation(zone, row))


def refine_reading_k(font, lean):
    # Relieve the stem contact and the junction of the two diagonals.
    # Keep the stem width, arm tips, leg landing and advance intact.
    name = font.getBestCmap()[ord('k')]
    glyph = font['glyf'][name]
    assert glyph.endPtsOfContours == [11] and all(b & 1 for b in glyph.flags)
    row = [(0, 0)] * 16
    for i, dx, dy in ((3, 0, -10), (6, -10, 0), (9, 0, 8), (10, 0, 14)):
        row[i] = (4 * round(dx + lean * dy), 4 * dy)
    for zone, sign in reading_profile():
        values = [(x * sign, y * sign) for x, y in row]
        font['gvar'].variations[name].append(TupleVariation(zone, values))


def refine_text_x(font, lean):
    # Inset the four inside corners equally at the two text masters.
    # Keep the ends, advance and display drawing fixed. Follow the italic
    # slope when shifting the top and bottom corners vertically.
    name = font.getBestCmap()[ord('x')]
    assert len(font['glyf'][name].coordinates) == 12
    row = [(0, 0)] * 16
    for i, dx, dy in ((1, 8, 0), (4, 0, -14), (7, -8, 0), (10, 0, 14)):
        row[i] = (round(4 * (dx + lean * dy)), 4 * dy)
    for zone, sign in profile():
        values = [(x * sign, y * sign) for x, y in row]
        font['gvar'].variations[name].append(TupleVariation(zone, values))


def apply(font):
    assert font['head'].unitsPerEm == 8000
    assert all(c in RELIEF for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    lean = tan(radians(-font['post'].italicAngle))
    forms = variants(font)
    # Use the same optical tents as the fine join adjustments. They
    # vanish at the display master. The correction peaks at Regular, is reduced
    # for Light, and tapers to zero at Bold in the existing weight map.
    # Reuse the 15-degree master. Adding an extra knot would change
    # which intermediate display outlines are rounded to the 2k grid.
    mid_cut = 15
    mid_axis = (mid_cut - 28) / 28
    for size, strength, peak in ((7.5, 1., -1), (10.5, .86, -.6)):
        samples = [
            [font.getGlyphSet(location=dict(wght=w, TCUT=cut, opsz=size))
             for w in (300, 400)] for cut in (28, mid_cut, 0)
        ]
        regions = [(region, sign) for region, sign in profile()
                   if region['opsz'][1] == peak]
        for char, amount in RELIEF.items():
            for name in set(forms[char]):
                if font['glyf'][name].isComposite():
                    continue  # composite letters inherit the corrected base
                rows = [direction(name, char, *pair, lean) for pair in samples]
                joins = join_relief(char, len(rows[0]) - 4, lean)
                for row, (_, regular) in zip(rows, samples):
                    for i, (x, y) in enumerate(row):
                        dx, dy = joins.get(i, (0, 0))
                        row[i] = x*amount + dx, y*amount + dy
                    if char in 'ft':
                        ease_bar(char, regular[name]._getGlyphInstance(), row, lean,
                                 9 if char == 'f' else 6)

                # Derived letters use a different intermediate optical master.
                # Keep its existing breakpoint so the grid fitter cannot
                # re-round their advances when we change only the outlines.
                def optical_region(region):
                    if char not in 'ÆŒØŁłẞ':
                        return region
                    zone = tuple(-.7 if x == -.6 else x for x in region['opsz'])
                    return dict(region, opsz=zone)

                def append(support, values):
                    if any(dx or dy for dx, dy in values):
                        font['gvar'].variations[name].append(TupleVariation(support, values))
                for region, sign in regions + [(dict(regions[0][0], wght=(-1,-1,0)), -.45)]:
                    region = optical_region(region)
                    scale = strength * sign
                    base, mid, flat = [[(round(dx*scale), round(dy*scale))
                                        for dx, dy in row] for row in rows]
                    append(region, base)
                    for tent, target in (((-1, mid_axis, 0), mid), ((-1, -1, mid_axis), flat)):
                        append(dict(region, TCUT=tent),
                               [(u-x, v-y) for (u,v),(x,y) in zip(target, base)])
    display_joins(font, lean)
    refine_text_x(font, lean)
    refine_reading_k(font, lean)
    refine_medium_text(font, lean)
    refine_small_joins(font, lean)
    refine_superior_two(font)
    refine_r_shoulder(font, lean)
    refine_display_joins(font, lean)
    align_g_bowl(font, lean)
