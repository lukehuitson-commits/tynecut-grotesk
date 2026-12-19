"""Text and display kerning for proportional lining figures, in 8000/em units."""
from kern76 import add_lookup
from text81 import variants
from master87 import weight_profile
from verify79 import require

# Columns correspond to 0 1 2 3 4 5 6 7 8 9. These are additional
# corrections to the existing kern table, which already allows for e.g.
# the flag of the 1 and the top curve of the pound sign.
AFTER_ONE  = (-48, -120, -88, -104, -112, -80, -48, -72, -72, -56)
BEFORE_ONE = (-96, -120, -208, -104, -232, -256, -104, -96, -120, -96)
POUND      = (-136, -112, -104, -136, -304, -248, -144, -160, -144, -104)
# The truss X has a wider middle and projects further into the space
# beside the figure than the regular crossing X.
X_KERNS = {
    12: (-384, -424, -376, -352, -424, -336, -368, -256, -352, -344),
    14: (-264, -296, -272, -240, -304, -224, -256, -160, -240, -224),
}

def apply(f):
    forms = variants(f)
    digits = [forms[str(i)][0] for i in range(10)]
    require(f['head'].unitsPerEm == 8000, 'figure kerning em')
    require({len(f['glyf'][n].coordinates) for n in forms['X']} == set(X_KERNS),
            'expected crossing X and truss X')
    # Only target Unicode figures. The optional tnum and sups substitutions
    # use different glyphs and must never inherit these adjustments.
    changes = {}
    for i, digit in enumerate(digits):
        changes[digits[1], digit] = AFTER_ONE[i]
        if i != 1:
            changes[digit, digits[1]] = BEFORE_ONE[i]
        changes[forms['£'][0], digit] = POUND[i]
        for x in forms['X']:
            changes[x, digit] = X_KERNS[len(f['glyf'][x].coordinates)][i]
    require(len(changes) == 49, 'figure kerning coverage')
    add_lookup(f, {pair: [(support, sign * amount) for support, sign in weight_profile()]
                   for pair, amount in changes.items()})
