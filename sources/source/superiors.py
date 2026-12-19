"""Superior figures for Tynecut. All coordinates use the source 8000-unit em.

The small outlines need extra stroke weight to read at their reduced size.
Sample each figure's existing design at a slightly heavier weight, keeping all
mitre and optical-size interactions intact. The shift tapers off in Black to
protect the counters of 6, 8 and 9. Both Unicode and OpenType use these glyphs.
"""
from copy import deepcopy
from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import supportScalar

DIGITS = '⁰¹²³⁴⁵⁶⁷⁸⁹'
SCALE = 0.565
# Locations in the original variable figures for Light, Regular, Bold, Black.
# Weight is normalised on a 300 / 400 / 900 design axis.
SAMPLES = (-0.50, 0.21, 0.72, 1.0)  # 350, 505, 760, 900
# Extra left and right space, in thousandths of an em. The top of 7 projects
# beyond its origin at maximum mitre, unlike the full curves.
PADS = {'1': (9, 7), '2': (9, 11), '4': (8, 11), '7': (15, 10)}


def _resample(variations, count):
    """Re-express each axis combination relative to the new regular master."""
    weights = sorted({t.axes['wght'] for t in variations if 'wght' in t.axes})
    assert len(weights) == 3
    blends = {}
    for region in weights:
        values = [supportScalar({'wght': x}, {'wght': region}) for x in SAMPLES]
        a, default, b, c = values
        blends[region] = (
            (None, default), (weights[0], a-default),
            (weights[1], b-default), (weights[2], c-default))
    result = {}
    for t in variations:
        assert len(t.coordinates) == count
        other = {axis: support for axis, support in t.axes.items() if axis != 'wght'}
        coords = GlyphCoordinates(t.coordinates)
        for region, amount in blends.get(t.axes.get('wght'), ((None, 1),)):
            if amount == 0:
                continue
            target = dict(other, wght=region) if region else other
            key = tuple(sorted(target.items()))
            if key not in result:
                result[key] = GlyphCoordinates.zeros(count)
            result[key] += coords * (amount * SCALE)
    return result


# Side-specific clearances for long mitre tips in e.g. T⁰, t² and ⁷7.
# Values at Bold and Black. Fade them out when the mitre falls below 18°.
_RELIEF = {
    '0': ((0, 2), (13, 12)),
    '1': ((0, 0), (5, 6)),
    '2': ((0, 0), (8, 0)),
    '4': ((6, 0), (4, 5)),
    '6': ((0, 0), (11, 0)),
    '7': ((0, 5), (14, 15)),
    '9': ((6, 2), (13, 12)),
}


def _protect(data, digit, count):
    if digit not in _RELIEF:
        return
    weights = sorted({dict(key)['wght'] for key in data if 'wght' in dict(key)})
    start = -10/28
    for weight, (left, right) in zip(weights[1:], _RELIEF[digit]):
        if not (left or right):
            continue
        delta = GlyphCoordinates([(8*left, 0)] * (count-4) +
                                 [(0, 0), (8*(left+right), 0), (0, 0), (0, 0)])
        for angle in (None, (-1,-1,start), (-1,start,0)):
            key = (('wght',weight),)
            if angle:
                key = (('TCUT',angle),) + key
            if key not in data:
                data[key] = GlyphCoordinates.zeros(count)
            data[key] += delta * (-1 if angle else 1)


def add(font, register):
    cmap = font.getBestCmap()
    cap = font['OS/2'].sCapHeight
    for digit, char in zip('0123456789', DIGITS):
        base = cmap[ord(digit)]
        glyph = deepcopy(font['glyf'][base])
        left, right = PADS.get(digit, (9, 9))
        coords = glyph.coordinates
        data = _resample(font['gvar'].variations[base], len(coords)+4)
        _protect(data, digit, len(coords)+4)
        default = data.pop(())
        coords *= SCALE
        coords.translate((left*8, cap*(1-SCALE)))
        coords += GlyphCoordinates(default[:-4])
        coords.toInt()
        glyph.recalcBounds(font['glyf'])
        advance = otRound(font['hmtx'][base][0]*SCALE + (left+right)*8 + default[-3][0])
        variations, width = [], []
        for axes, delta in data.items():
            delta.toInt()
            if not any(x or y for x, y in delta):
                continue
            support = dict(axes)
            variations.append(TupleVariation(support, list(delta)))
            if delta[-3][0]:
                width.append((support, delta[-3][0]))
        register(char, 'uni%04X' % ord(char), glyph, (advance, glyph.xMin), variations, width)
