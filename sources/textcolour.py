"""Balance Latin text and display joins without changing the spacing grid."""
from math import radians, tan
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from text81 import profile, variants
from master87 import display_profile, weight_profile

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
        offsets = {3: (0, -14), 7: (0, -14), 11: (0, 14)}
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
        'w': (13, {3: (0, -22), 7: (0, -22), 11: (0, 24)}),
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
    # vanish at 15pt (20px). The correction peaks at Regular, is reduced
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
    refine_superior_two(font)
    refine_r_shoulder(font, lean)
