"""Apply the approved Tighter spacing from the Study 79 reading proof.
Run after tabular79.py on the proportional/tnum variable fonts.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from kern76 import save
from verify79 import parity,figures,require

def tighten(f):
    require(f['name'].getDebugName(5)=='Version 1.079', 'expected Study 79')
    units=f['head'].unitsPerEm
    space=f.getBestCmap()[32]
    require(units==8000 and f.getBestCmap()[160]==space,'unexpected space mapping')
    advance,bearing=f['hmtx'][space]
    require((advance,bearing)==(2128,0),'unexpected input space')
    # 1/40 em matches CSS word-spacing: -0.025em. Existing optical
    # adjustments use relative deltas in HVAR and gvar. Leave both intact.
    f['hmtx'][space]=(advance-units//40,bearing)
    f['head'].fontRevision=1.080
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.079','1.080').encode(rec.getEncoding())

def check(base):
    with TTFont(base.with_suffix('.ttf')) as f,TTFont(base.with_suffix('.woff2')) as web:
        parity(f,web)
        for font in [f,web]:
            figures(font,'Italic' in base.name,version='1.080')
            space=font.getBestCmap()[32]
            require(space==font.getBestCmap()[160],'no-break space')
            for w in (300,400,700,900):
                for a in (0,14,28):
                    for optical,expected in [(7.5,2168),(9,2088),(10.5,2088),(12,2008),(13.5,2008),(15,1928)]:
                        gs=font.getGlyphSet(location=dict(wght=w,TCUT=a,opsz=optical))
                        require(round(gs[space].width)==expected,'spacing',w,a,optical)
    print(base.name,'desktop and web OK')

def build(src=Path('Fonts'),dest=Path('Fonts')):
    paths=sorted(src.glob('Tynecut*-VF.ttf'))
    require(len(paths)==4,'need both upright and italic families')
    for path in paths:
        with TTFont(path) as f:
            f.ensureDecompiled()
            tighten(f)
            save(f,dest/path.stem)
        check(dest/path.stem)
if __name__=='__main__':build()
