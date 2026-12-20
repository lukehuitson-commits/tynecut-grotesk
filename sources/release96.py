"""Build both OFL styles and their WOFF2 files on the production grid."""
from pathlib import Path
import os,shutil
from fontTools.ttLib import TTFont
import grid95,master87,math96,marks96,rupee96,support96,textcolour
from kern76 import save
from release94 import setname

HERE=Path(__file__).resolve().parent
OFL='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org'
WEB='https://www.lukehuitson.com'
STYLES=('TynecutGrotesk','TynecutGrotesk-Italic')
VERSION = '1.101'
VENDOR='LHUI'  # Luke Huitson. Working identifier, unregistered.
STAMP=1797638400+2082844800 # 19 December 2026 UTC, OpenType epoch

def prepare(f,license_file):
    f.ensureDecompiled()
    old=f.getGlyphOrder()[:]
    assert len(old)==409 and f['head'].unitsPerEm==8000
    math96.apply(f)
    support96.apply(f)
    marks96.apply(f)
    rupee96.apply(f)
    master87.refine_pairs(f)
    textcolour.apply(f)
    names=f['name']
    notice=license_file.read_text().splitlines()[0]
    assert notice.startswith('Copyright 2026 The Tynecut Grotesk Project Authors (')
    for i,t in [(0,notice),(8,'Luke Huitson'),(11,WEB+'/tynecut-grotesk'),(12,WEB),
                (13,OFL),(14,'https://openfontlicense.org')]:
        setname(names,i,t)
    f['head'].fontRevision = float(VERSION)
    setname(names,5,'Version '+VERSION)
    setname(names,3,VERSION+';'+VENDOR+';'+names.getDebugName(6))
    s=f['OS/2']
    s.fsType=0
    s.achVendID=VENDOR
    s.recalcUnicodeRanges(f)
    s.recalcCodePageRanges(f)
    s.recalcAvgCharWidth(f)
    f['head'].created=f['head'].modified=STAMP
    assert f.getGlyphOrder()[:len(old)]==old
    assert len(f.getBestCmap())==377 and len(f.getGlyphOrder())==430
    assert len(f['HVAR'].table.AdvWidthMap.mapping)==430
    return f

def build(src=Path('FullPrecision'),work=Path('Licensed'),dest=Path('Fonts'),license_file=HERE.parent/'OFL.txt'):
    work.mkdir(parents=True,exist_ok=True)
    for stem in STYLES:
        with TTFont(src/(stem+'-VF.ttf'),recalcTimestamp=False) as font:
            prepare(font,license_file)
            save(font,work/(stem+'-VF'))
    grid95.build(work,dest)

def deliver(dest,fonts=Path('Fonts'),license_file=HERE.parent/'OFL.txt'):
    for stem in STYLES:
        for ext in ('ttf','woff2'):
            folder=dest/'fonts'/ext
            folder.mkdir(parents=True,exist_ok=True)
            name=stem+'[TCUT,opsz,wght].'+ext
            shutil.copy2(fonts/(stem+'-VF.'+ext),folder/name)
    if (dest/'OFL.txt').resolve()!=license_file.resolve():
        shutil.copy2(license_file,dest/'OFL.txt')

if __name__=='__main__':build()
