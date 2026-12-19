"""Study 87. Additional text kerning for both cuts and both forms of I and K."""
import string
from kern76 import add_lookup
from text81 import variants, profile
from text83 import spacing
from verify79 import require

# In 8000 units/em. Each triple holds the 28° change, the extra amount at
# 10px, and the difference at 0°. The existing kern is already substantial
# at the shoulder of r. Limit the change by the actual terminal clearance.
PAIRS = {
    'ry':(-128,0,48), 'rv':(-152,0,56), 'rw':(-128,0,48),
    'rf':(-56,0,-64),
    # Keep additional clearance between r and n so the two stems do not
    # read as m. Leave the general right bearing of r alone.
    'rn':(-104,0,0), 'rm':(-144,0,0),
    'Ev':(-280,0,0), 'Ew':(-280,0,0), 'Ey':(-280,0,0),
    'kw':(-200,0,0), 'kv':(-200,0,0), 'ky':(-200,0,0),
    'ff':(-144,0,-16),
}
for ch in string.ascii_lowercase:
    PAIRS['K'+ch]=(-120 if ch in 'acdegoqs' else -80,0,0)

QUOTES = {'’':-320, "'":-320}

def apply(f):
    """Add the two optical kern lookups before combining stylistic sets."""
    require(f['head'].unitsPerEm==8000, 'unexpected em')
    forms=variants(f)
    require(len(forms['K'])==2 and len(forms['I'])==2, 'missing ss14/ss15')
    spacing(f,forms,bool(f['head'].macStyle & 2),values=PAIRS)
    # Only the two unaccented I forms. A mark above I needs its existing room.
    add_lookup(f,{(name,forms[q][0]):[(support,sign*units) for support,sign in profile()]
                  for name in forms['I'] for q,units in QUOTES.items()})
