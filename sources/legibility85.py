"""A short foot for the small Grotesk l. Keep the plain I and both 1s."""
import math
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from text81 import profile
from verify79 import require


def apply(f):
    if 'Grotesk' not in f['name'].getDebugName(1):
        return
    name=f.getBestCmap()[ord('l')]
    g=f['glyf'][name]
    require(g.endPtsOfContours==[3] and not g.program.getBytecode(),'l topology')
    # Match the two curves of t in a narrower space. Collapse the added
    # points onto the existing two corners outside the optical range.
    anchor=(0,1,2,3,3,3,3,3,3,0)
    variations=f['gvar'].variations[name]
    for t in variations:
        t.coordinates=[t.coordinates[i] for i in anchor]+t.coordinates[-4:]
    g.coordinates=GlyphCoordinates([g.coordinates[i] for i in anchor])
    g.flags=bytearray([1,1,1,1,0,1,1,1,1,0])
    g.endPtsOfContours=[9]
    lean=math.tan(math.radians(-f['post'].italicAngle))
    rise=g.coordinates[3][1]
    for zone,sign in profile():
        # The 10px cut already has more tracking than 14px.
        reach=560 if zone['opsz'][1]==-1 else 448
        foot=[(0,1000),(0,0),(0,0),(0,920),(0,552),(312,552),
              (reach,552),(reach,-24),(272,-24),(0,-24)]
        # Level the foot on the angled cut while retaining the top cut.
        offset=[88,0,0,-rise,-rise,-rise,-rise,-rise,-rise,88]
        cut=[(x,y+d) for (x,y),d in zip(foot,offset)]
        straight=[(0,-d) for d in offset]
        for support,moves in ((zone,cut),(dict(zone,TCUT=(-1,-1,0)),straight)):
            vector=[(sign*round(x+lean*y),sign*y) for x,y in moves]+[(0,0)]*4
            variations.append(TupleVariation(support,vector))
