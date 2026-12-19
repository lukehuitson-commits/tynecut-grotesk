"""Bridge T. Concentric arcs, mirrored end cuts and the regular T stem."""
from math import asin, cos, radians, sin, sqrt, tan
from optical import overshoot

def crossbar(w, angle):
    # Original T sidebearings, stem, cut width and baseline position.
    x = 284
    stem = 130 + (w - 600) * .148
    half = stem / 2
    a = radians(angle)
    left, right = x - half, x + half
    foot = -overshoot('T', angle)
    reach = 219 + half
    tip = reach + half * tan(a)
    # The slight easing of the central arch keeps the ends above the
    # x-height as the stroke thickens. The round apex aligns with O.
    rise = (62, 60, 57, 52)[w // 200 - 1]
    outer = (reach**2 + rise**2) / (2 * rise) + half
    inner = outer - stem
    y = 712 - outer
    high = sqrt(outer**2 - tip**2)
    # Intersect a ray from each outer tip with the inner circle.
    projection = tip * sin(a) + high * cos(a)
    travel = projection - sqrt(projection**2 - (outer**2 - inner**2))
    heel = tip - travel * sin(a)
    low = high - travel * cos(a)
    shoulder = y + sqrt(inner**2 - half**2)

    def arc(r, start, end):
        first, last = asin(start/r), asin(end/r)
        step = (last - first) / 4
        control = r / cos(step/2)
        out = []
        for j in range(4):
            t = first + (j + .5) * step
            u = first + (j + 1) * step
            out.append(f'Q{x+control*sin(t):.8f} {y+control*cos(t):.8f} '
                       f'{x+r*sin(u):.8f} {y+r*cos(u):.8f}')
        return ''.join(out)
    return (f'M{left} {foot}V{shoulder}' + arc(inner, -half, -heel) +
            f'L{x-tip} {high+y}' + arc(outer, -tip, 0) + arc(outer, 0, tip) +
            f'L{x+heel} {low+y}' + arc(inner, heel, half) +
            f'V{foot+stem*tan(a)}Z')

def plot(pen, w, angle, pad):
    """Use implicit TrueType midpoints to keep the curves tangent after rounding."""
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path
    recorder = RecordingPen()
    parse_path(crossbar(w, angle), recorder)
    def xy(p):
        return round(8*(p[0]+pad)), round(8*p[1])
    controls = []
    for op, pts in recorder.value:
        if op == 'qCurveTo':
            controls.append(xy(pts[0]))
            end = xy(pts[1])
            if end == (round(8*(284+pad)), 5696):
                pen.qCurveTo(*controls, end)
                controls.clear()
        else:
            if controls:
                pen.qCurveTo(*controls, end)
                controls.clear()
            getattr(pen, op)(*map(xy, pts))

def space(result, weight, angle):
    """Keep clearance under the arched ends and between opposed tips."""
    i = weight // 200 - 1
    def add(pair, units):
        key = tuple(pair)
        result[key] = result.get(key, 0) + units
    # Facing upper corners project further with increasing terminal angles.
    def ramp(start, peak):
        return peak * max(0, angle-start) / (28-start)
    add('TT', ramp((18, 9, 9, 9)[i], (12, 32, 44, 59)[i]))
    add('FT', ramp(21, (5, 10, 6, 0)[i]))
    add('T7', ramp((18, 18, 15, 9)[i], (0, 0, 17, 39)[i]))
    if weight == 800:
        for pair, peak in [('TI', 4), ('TW', 10), ('WT', 9), ('TZ', 14)]:
            add(pair, ramp(15, peak))
        add('Ts', max(0, 9-angle))
    # At shallower angles the underside of the arm drops close to the
    # x-height. Let upright and diagonal pairs tuck back in as it lifts.
    def ease(peak, end):
        return peak[i] * max(0, 1-angle/end[i])
    for ch in 'mnpru':
        add('T'+ch, ease((0, 27, 44, 44), (1, 12, 18, 21)))
    for ch in 'vwxy':
        add('T'+ch, ease((0, 40, 62, 67), (1, 12, 18, 24)))
    add('Tz', (0, 26, 39, 46)[i])
