"""Build Tynecut's 8,000-unit sources in isolation. No prebuilt fonts are read.

Tested on CPython 3.9.6 with fonttools==4.60.2 and Brotli==1.2.1.
HarfBuzz's hb-shape enables additional checks when installed.
Run python3 buildsource96.py next to the drawing scripts. Only the
four completed working fonts are copied into FullPrecision/.
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FILES = """\
accents92.py
apostrophe78.py
bearings59.py
build74.py
caps92.py
checks91.py
contact92.py
core90.py
corecheck90.py
e91.py
e91data.py
editorial90.py
family90.py
figures85.py
figurestroke.py
italic76.py
italicspacing77.py
joins85.py
k91.py
kern76.py
kerns85.py
legibility85.py
letters90.py
lowerstroke.py
master87.py
math90.py
position90.py
protect92.py
punct90.py
quotes87.py
release94.py
shoulder90.py
source/Tynecut.py
source/accent_shapes.py
source/ae68.py
source/atmark.py
source/bowls.py
source/caps.py
source/caps12.py
source/clearance67.py
source/clearance68.py
source/clearance75.py
source/counters70.py
source/crossings.py
source/crown.py
source/currency.py
source/eye69.py
source/families.py
source/figures.py
source/insideS72.py
source/iron.py
source/keyboard.py
source/latin67.py
source/latin68.py
source/loops.py
source/lower.py
source/markcurves70.py
source/markpen.py
source/marks.py
source/oe68.py
source/optical.py
source/outer71.py
source/punctuation.py
source/refinements.py
source/rivers.py
source/roundfig.py
source/semicircle.py
source/sharps68.py
source/shoulder.py
source/shoulders12.py
source/small.py
source/spacing.py
source/steel.py
source/strokes68.py
source/superiors.py
source/tyne.py
spaces80.py
symbols59.py
symbols90.py
tabular79.py
terminal90.py
text81.py
text82.py
text83.py
text84.py
ty93.py
upperstroke.py
verify79.py
verify94.py
version93.py
weights88.py
""".splitlines()
STAGES = (
    'kern76.py', 'italicspacing77.py', 'apostrophe78.py', 'tabular79.py',
    'spaces80.py', 'text81.py', 'text82.py', 'text83.py', 'text84.py',
)
ASSEMBLY = (
    'family90.py', 'k91.py', 'accents92.py', 'ty93.py', 'version93.py',
    'release94.py',
)

def optical_masters():
    """Only the production branch of build74.make. Omit historical previews."""
    import copy
    from io import BytesIO
    import build74 as optical
    import families, latin67, eye69
    from fontTools.ttLib import TTFont

    for edition, family in families.editions.items():
        stem = family.replace(' ', '') + '-VF'
        outlines, _ = optical.calc_drawing_deltas(edition)
        with TTFont(Path('source', stem + '.ttf')) as font:
            font.ensureDecompiled()
            optical.add_axis(font)
            optical.match_rounds(font, edition, True)
            for name, deltas in outlines.items():
                size = len(font['glyf'][name].coordinates) + 4
                assert all(len(v.coordinates) == size for v in deltas), name
                font['gvar'].variations[name].extend(copy.deepcopy(deltas))
            optical.add_spacing(font, edition, rounds=True)
            # Round support coordinates at the same point in the process.
            buf = BytesIO()
            font.save(buf)
        buf.seek(0)
        with TTFont(buf) as font:
            latin67.extend(font)
            eye69.apply(font)
            font.save(optical.ROOT / (stem + '.ttf'))

def export(fonts, destination):
    """Use the approved drawing timestamps so regenerated inputs stay identical."""
    from fontTools.ttLib import TTFont
    stamps = {'TynecutGrotesk-VF': 3880559999, 'TynecutGrotesk-Italic-VF': 3880559225}
    destination.mkdir(exist_ok=True, parents=True)
    for stem, modified in stamps.items():
        with TTFont(fonts / (stem + '.ttf'), recalcTimestamp=False) as font:
            font['head'].created = 3880516525
            font['head'].modified = modified
            for flavor in (None, 'woff2'):
                font.flavor = flavor
                font.save(destination / (stem + '.' + (flavor or 'ttf')))

def build(destination=None):
    """Compile the original editable drawings. Never touch legacy proof assets."""
    destination = Path(destination) if destination is not None else HERE / 'FullPrecision'
    env = dict(os.environ, PYTHONHASHSEED='0', SOURCE_DATE_EPOCH='1797638400')
    with tempfile.TemporaryDirectory(prefix='tynecut-') as directory:
        work = Path(directory)
        (work / 'source').mkdir()
        for filename in [*FILES, 'buildsource96.py']:
            shutil.copyfile(HERE / filename, work / filename)
        def run(*args, cwd=work):
            subprocess.run([sys.executable, *args], cwd=cwd, env=env, check=True)
        run('-c', 'import Tynecut, families\nfor e in families.editions: Tynecut.build_family(e)',
            cwd=work / 'source')
        run('-c', 'import buildsource96 as builder; builder.optical_masters()')
        for stage in STAGES:
            print(stage, flush=True)
            run(stage)
        (work / 'Fonts').rename(work / 'stages')
        (work / 'Fonts').mkdir()
        for stage in ASSEMBLY:
            print(stage, flush=True)
            run(stage)
        run('verify94.py')
        fonts = sorted((work / 'Fonts').glob('TynecutGrotesk*-VF.*'))
        assert len(fonts) == 4 and {p.suffix for p in fonts} == {'.ttf', '.woff2'}
        export(work / 'Fonts', destination)
    print('Full precision fonts written to', destination, flush=True)

if __name__ == '__main__':
    build()
