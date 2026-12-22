"""Build both OFL styles and their WOFF2 files on the production grid."""
from pathlib import Path
import os,shutil
from fontTools.ttLib import TTFont
import grid95,master87,math96,marks96,rupee96,support96,textcolour
from kern76 import save
from family90 import append_rows, data_row, support_key
from release94 import setname

HERE=Path(__file__).resolve().parent
OFL='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org'
WEB='https://www.lukehuitson.com'
STYLES=('TynecutGrotesk','TynecutGrotesk-Italic')
VERSION = '1.101'
VENDOR='LHUI'  # Luke Huitson. Working identifier, unregistered.
STAMP=1797638400+2082844800 # 19 December 2026 UTC, OpenType epoch

def display_space(f):
    # A 0.012 em reduction in display, shared by regular and no-break
    # spaces. Compensate at the existing optical peaks so the advance
    # stays unchanged through 10.5pt and eases into the new fit by 15pt.
    space = f.getBestCmap()[32]
    assert f.getBestCmap()[160] == space
    width, bearing = f['hmtx'][space]
    amount = 96  # 24 units on the production grid
    f['hmtx'][space] = width - amount, bearing
    advances = f['HVAR'].table.AdvWidthMap.mapping
    row = data_row(f, 'HVAR', advances[space])
    for variation in f['gvar'].variations[space]:
        assert set(variation.axes) == {'opsz'}
        peak = variation.axes['opsz'][1]
        relief = round(amount * min(1, -peak / .6))
        dx, dy = variation.coordinates[-3]
        variation.coordinates[-3] = dx + relief, dy
        row[support_key(variation.axes)] += relief
    advances.update(append_rows(f, 'HVAR', {space: row}))


def reading_sizes(f):
    # Keep the original positions through 12pt. Ease more gradually into
    # display, retaining one sixth of the 10.5pt drawing at 15pt. Remap
    # after constructing all masters in their original design space.
    sizes = f['avar'].segments['opsz']
    assert sizes[-4819/16384] == -3277/16384 and sizes[-1928/16384] == 0
    sizes[-4819/16384] = -4096/16384  # 13.5pt (18px)
    sizes[-1928/16384] = -1638/16384  # 15pt (20px)


def prepare(f,license_file):
    f.ensureDecompiled()
    old=f.getGlyphOrder()[:]
    assert len(old)==409 and f['head'].unitsPerEm==8000
    math96.apply(f)
    support96.apply(f)
    marks96.apply(f)
    rupee96.apply(f)
    master87.refine_pairs(f)
    display_space(f)
    textcolour.apply(f)
    reading_sizes(f)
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
