"""Refine the remaining diagonal junctions and six small-text pairs."""
import math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from kern76 import save
from text81 import profile,variants
from text83 import spacing
from verify79 import require

# In font units (8000/em), (28-degree value, extra at 10px, straight-cut
# difference). Reuse the existing letter classes, including accented forms.
# The rf crossbar projects further at 28 degrees. ry is tighter at zero.
PAIRS={
    'ry':(-96,0,32), 'rw':(-88,0,0), 'rv':(-72,0,0),
    'rf':(-32,0,-32), 'rs':(-96,0,0), 'Wi':(-120,0,0)
}

# Key by contour topology so the ss16 truss and the crossing X get
# their own optical adjustments regardless of which is the default.
# Move the interior vertices only. Keep the A arch and all feet intact.
JOINS={
    ('W',13):{3:(0,-72),6:(0,-72),11:(0,104)},
    ('w',13):{3:(0,-88),6:(0,-88),11:(0,96)},
    ('k',12):{3:(0,-32),6:(-32,0),9:(8,24),10:(0,32)},
    ('A',49):{23:(0,80)},
    ('A',11):{10:(0,80)},
    ('M',13):{3:(0,-96),8:(0,120),11:(0,120)},
    ('N',10):{3:(0,-56),8:(0,56)},
    ('V',7):{3:(0,-112)},
    ('X',14):{1:(24,0),8:(-24,0),4:(0,-32),5:(0,-32),11:(0,32),12:(0,32)},
    ('X',12):{1:(16,0),7:(-16,0),4:(0,-56),10:(0,56)},
    ('Y',9):{4:(0,-80)}
}

def adjust(f):
    require(f['name'].getDebugName(5)=='Version 1.083','expected Study 83')
    require(f['head'].unitsPerEm==8000,'em')
    forms=variants(f)
    lean=math.tan(math.radians(-f['post'].italicAngle))
    seen=set()
    for char in 'WwkAMNVXY':
        shear=lean*(.90 if char in 'WwAVXY' else 1)
        for name in forms[char]:
            n=len(f['glyf'][name].coordinates)
            key=(char,n)
            require(key in JOINS and key not in seen,'topology',name)
            seen.add(key)
            vector=[(0,0)]*(n+4)
            for i,(dx,dy) in JOINS[key].items():
                vector[i]=(round(dx+shear*dy),dy)
            for support,sign in profile():
                coords=[(x*sign,y*sign) for x,y in vector]
                f['gvar'].variations[name].append(TupleVariation(support,coords))
    require(seen==set(JOINS),'missing alternates')
    spacing(f,forms,bool(f['head'].macStyle&2),PAIRS)
    f['head'].fontRevision=1.084
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.083','1.084').encode(rec.getEncoding())

def build(src=Path('Fonts'),dest=Path('Fonts')):
    paths=sorted(src.glob('Tynecut*-VF.ttf'))
    require(len(paths)==4,'expected four faces')
    for path in paths:
        with TTFont(path) as f:
            f.ensureDecompiled()
            adjust(f)
            save(f,dest/path.stem)
        print('Built',path.stem,flush=True)
if __name__=='__main__':build()
