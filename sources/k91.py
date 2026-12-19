"""Study 91. Taper just the underside of the lowercase k at the stem."""
from pathlib import Path
from itertools import product
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from core90 import Master, WEIGHTS
from shoulder90 import SIZES, tents
from kern76 import save

# Share of the original stem contact removed in display and 10px.
# In Black, the leg starts very near the stem. Use the more modest
# taper there to leave an ascending underside with the leg fixed.
TAPER={300:(.18,.15),350:(.19,.15),500:(.18,.16),700:(.165,.16),900:(.15,.15)}

def offsets(master):
    p=master.glyph('k').coordinates
    display,small=TAPER[master.w]
    cut=display+(small-display)*max(0,(10.5-master.opsz)/3)
    # Keep the original twelve corners. Only the inner corner at 10
    # slides up the stem. The top edge and both leg anchors stay fixed.
    lift=round((p[3][1]-p[10][1])*cut)
    shift=round(lift*(p[3][0]-p[10][0])/(p[3][1]-p[10][1]))
    row=GlyphCoordinates([(0,0)]*16)
    row[10]=(shift,lift)
    assert p[10][1]+lift<min(p[9][1],p[3][1])
    return row

def apply(f):
    n=f.getBestCmap()[ord('k')]
    g=f['glyf'][n]
    assert g.endPtsOfContours==[11] and all(b&1 for b in g.flags)
    variants=f['gvar'].variations[n]
    assert all(t.coordinates[i]==(0,0) for t in variants if 'TCUT' in t.axes for i in (3,9,10))
    d={(w,o):offsets(Master(f,w,28,o)) for w,o in product(WEIGHTS,SIZES)}
    base=d[350,15]
    g.coordinates+=GlyphCoordinates(base[:-4])
    added=[]
    def add(region,delta):
        if any(x or y for x,y in delta):
            added.append(TupleVariation(region,list(delta)))
    for w,aw in tents(f,'wght',WEIGHTS):
        add({'wght':aw},d[w,15]-base)
        for o,ao in tents(f,'opsz',SIZES):
            add({'wght':aw,'opsz':ao},d[w,o]-d[w,15]-d[350,o]+base)
    for o,ao in tents(f,'opsz',SIZES):
        add({'opsz':ao},d[350,o]-base)
    variants[-3:-3]=added
    g.recalcBounds(f['glyf'])

def build(source=Path('Fonts')):
    for file in sorted(source.glob('TynecutGrotesk*-VF.ttf')):
        with TTFont(file) as f:
            f.ensureDecompiled()
            assert f['name'].getDebugName(5)=='Version 1.090'
            apply(f)
            import e91
            e91.apply(f)
            f['head'].fontRevision=1.091
            for rec in f['name'].names:
                value=rec.toUnicode()
                if '1.090' in value:
                    rec.string=value.replace('1.090','1.091').encode(rec.getEncoding())
            save(f,Path('Fonts',file.stem))
            print(file.name,'1.091',flush=True)

if __name__=='__main__': build()
