"""Compile the original parametric sources and verify both release styles."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,subprocess
ROOT=Path(__file__).resolve().parent
SOURCES=ROOT/'sources'
sys.path.insert(0,str(SOURCES))
os.environ.setdefault('SOURCE_DATE_EPOCH','1797638400')
import buildsource96,release96,sharpness

def main():
    with TemporaryDirectory(prefix='tynecut-build-') as tmp:
        work=Path(tmp)
        buildsource96.build(work/'FullPrecision')
        release96.build(work/'FullPrecision',work/'Licensed',work/'Fonts')
        subprocess.run([sys.executable, str(SOURCES/'verify96.py'), '--reference', str(work/'Licensed'), '--fonts', str(work/'Fonts')],cwd=work,check=True)
        if '--proof' in sys.argv:
            for tool, args in [('marks96.py',['Fonts']),('compare95.py',['Licensed','Fonts','--all-pairs']),('verify_tabular.py',['--full']),('stack92.py',['Fonts','--all']),('checkty93.py',['Fonts','--full']),('capclear92.py',['Fonts','--floor','40'])]:
                subprocess.run([sys.executable,str(SOURCES/tool),*args],cwd=work,check=True)
        sharpness.deliver(work/'Fonts', ROOT)
        if '--keep-mitre' in sys.argv:
            release96.deliver(ROOT/'build'/'mitre',work/'Fonts')
    if '--ufo' in sys.argv:
        subprocess.run([sys.executable, str(SOURCES/'export_ufo.py')], check=True)
        subprocess.run([sys.executable, str(SOURCES/'verify_ufo.py'), '--input', str(ROOT/'build/ufo')], check=True)
    print('Built both Tynecut Grotesk styles in fonts/ttf and fonts/woff2.')
if __name__=='__main__':main()
