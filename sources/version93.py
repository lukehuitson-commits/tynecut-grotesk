"""Apply the shared family revision after drawing and spacing. Keep study numbers independent."""
from pathlib import Path
from fontTools.ttLib import TTFont
from kern76 import save

VERSION='1.100'

def stamp(font):
    old=font['name'].getDebugName(5).split(' ')[1]
    assert old in ('1.092','1.093',VERSION)
    font['head'].fontRevision=float(VERSION)
    for rec in font['name'].names:
        if rec.nameID in (3,5):
            text=rec.toUnicode()
            assert old in text
            rec.string=text.replace(old,VERSION).encode(rec.getEncoding())

def build(folder=Path('Fonts')):
    for stem in ('TynecutGrotesk-VF','TynecutGrotesk-Italic-VF'):
        base=folder/stem
        with TTFont(base.with_suffix('.ttf'),recalcTimestamp=False) as f:
            stamp(f)
            save(f,base)
        for ext in ('.ttf','.woff2'):
            with TTFont(base.with_suffix(ext)) as f:
                assert abs(f['head'].fontRevision-float(VERSION))<.00001
                assert f['name'].getDebugName(5)=='Version '+VERSION
                assert all(VERSION in r.toUnicode() for r in f['name'].names if r.nameID in (3,5))
                print(stem+ext,f['name'].getDebugName(5))
if __name__=='__main__':build()
