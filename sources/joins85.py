"""Study 87. Extra junction relief at 10px only, tapering out by 14px."""
import math
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from text81 import profile, variants
from verify79 import require

# Delta vectors in an upright 8000-unit em. Deepen existing inside cuts so
# the trap closes smoothly as text grows. Keep all outside tips and advance
# widths fixed. Identify the two K and X shapes by their contour topology.
JOINS = {
    ('W', 13): {3:(0,-96), 6:(0,-96), 11:(0,112)},
    ('w', 13): {3:(0,-64), 6:(0,-64), 11:(0,72)},
    # Give the diagonals room at the stems without moving the vertical
    # edges at cap height or the baseline. The N has one shared diagonal.
    ('N', 10): {3:(8,-32), 8:(-8,32)},
    ('M', 13): {8:(8,72), 11:(-8,72)},
    ('V', 7): {3:(0,-72)},
    ('X', 12): {1:(16,0), 7:(-16,0), 4:(0,-32), 10:(0,32)},
    # Bridge X. Preserve the short bar while easing the four diagonals.
    ('X', 14): {1:(24,0), 8:(-24,0)},
    ('K', 12): {3:(0,-40), 10:(0,40), 6:(-32,0), 9:(8,24)},
    ('K', 13): {3:(0,-16), 4:(0,-16), 10:(0,16), 11:(0,16), 7:(-40,0)},
    ('k', 12): {3:(0,-24), 10:(0,24), 6:(-24,0), 9:(8,16)},
    ('y', 8): {4:(0,-64)},
}

def apply(f):
    """Add only the 7.5pt optical region, with the existing weight taper."""
    require(f['head'].unitsPerEm == 8000, 'unexpected em size')
    forms = variants(f)
    lean = math.tan(math.radians(-f['post'].italicAngle))
    regions = [(support, sign) for support, sign in profile()
               if support['opsz'] == (-1, -1, -.6)]
    require(len(regions) == 3, 'expected small optical region')
    seen = set()
    for c in 'WwNMVXKky':
        shear = lean * (.9 if c in 'WwVXy' else 1)
        for name in forms[c]:
            glyph = f['glyf'][name]
            count = len(glyph.coordinates)
            key = (c, count)
            require(key in JOINS and key not in seen and
                    glyph.endPtsOfContours == [count-1], 'join topology', name)
            seen.add(key)
            vector = [(0,0)] * (count + 4)
            for i, (dx, dy) in JOINS[key].items():
                vector[i] = (round(dx + dy * shear), dy)
            for support, sign in regions:
                deltas = [(x * sign, y * sign) for x, y in vector]
                f['gvar'].variations[name].append(TupleVariation(support, deltas))
    require(seen == set(JOINS), 'missing join alternates')
