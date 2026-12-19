"""Check Tynecut's OpenType figures with HarfBuzz and fontTools.
Run python3 verify_tabular.py in the directory containing Fonts.
Pass --full for the complete Cartesian product of the test axes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from subprocess import check_output
from fontTools.ttLib import TTFont

WEIGHTS = (300, 350, 400, 500, 600, 700, 800, 900)
ANGLES = tuple(range(29))
OPTICAL = (7.5, 8.25, 9, 9.75, 10.5, 12, 13.5, 15)
DIGITS = '0123456789'
SUPER = '⁰¹²³⁴⁵⁶⁷⁸⁹'
TEXT = 'Tynecut & Gateshead café'
# Include all 100 ordered digit pairs as well as common punctuation.
SETS = (
    ('07:45', '11:10', '22:38', '15:30', '00:00'),
    ('£11.11', '£88.00', '£20.50', '£98.76', '£12.50'),
    ('€1,111.11', '€8,000.00', '€5,432.10', '€9,876.54'),
    ('01/11/1911', '29/08/2008', '14/05/1967'),
    ('11%', '28%', '30%', '99%'),
)
NUMBERS = ' '.join([DIGITS, ''.join(a+b for a,b in product(DIGITS, repeat=2))]
                   + [s for group in SETS for s in group])
# One run per instance. HB feature ranges use character positions.
CHUNKS = (
    ('plain', DIGITS+' '+TEXT, ()),
    ('off', DIGITS+' '+TEXT, ('tnum=0',)),
    ('bare', DIGITS, ('kern=0',)),
    ('table', NUMBERS+' '+TEXT, ('tnum=1',)),
    ('sups', DIGITS, ('sups=1',)),
    ('both', DIGITS, ('sups=1','tnum=1')),
)
line, spans, features = '', {}, ['kern=1']
for key, sample, flags in CHUNKS:
    start = len(line)
    line += sample
    spans[key] = slice(start, len(line))
    for flag in flags:
        tag, value = flag.split('=')
        features.append(f'{tag}[{start}:{len(line)}]={value}')
    line += ' '
FEATURES = '--features=' + ','.join(features)


def samples(full):
    if full:
        return list(product(WEIGHTS, ANGLES, OPTICAL))
    # Every integer angle at display size, every optical knot at three
    # mitres, and several off-grid points for the intermediate weights.
    return sorted(set(product(WEIGHTS, ANGLES, [15])) |
                  set(product(WEIGHTS, [0, 14, 28], OPTICAL)) |
                  {(553, 13, 10.125), (827, 26, 12.75), (375, 5, 8.625)})


def verify(path, locations, pool):
    with TTFont(path) as f:
        cmap = {chr(k): f.getGlyphID(v) for k,v in f.getBestCmap().items()}
        unit = f['head'].unitsPerEm
    def expected(text):
        return [cmap[c] for c in text]
    def ids(run):
        return [item['g'] for item in run]
    def metrics(run):
        return [(v['g'],v['ax'],v['dx'],v['dy']) for v in run]
    def instance(axes):
        w,a,o = axes
        def check(ok, message):
            if not ok:
                raise ValueError(f'{path.name} at {axes}: {message}')
        shaped = json.loads(check_output([
            'hb-shape', str(path), '--no-glyph-names', '--output-format=json',
            '--script=latn', '--language=en', FEATURES,
            f'--variations=wght={w},TCUT={a},opsz={o}', line]))
        check(len(shaped)==len(line) and all(v['cl']==i for i,v in enumerate(shaped)),
              'unexpected glyph clustering')
        plain,off,bare,table,sups,both = [shaped[spans[k]] for k,_,_ in CHUNKS]
        check(ids(plain)==expected(DIGITS+' '+TEXT), 'default substitution')
        check(metrics(plain)==metrics(off), 'default differs from explicit tnum=0')
        check(len({v['ax'] for v in bare})>1, 'default figures lost proportional spacing')
        check(metrics(plain[-len(TEXT):])==metrics(table[-len(TEXT):]), 'tnum changed text')
        check(ids(sups)==expected(SUPER), 'sups no longer gives the superscript digits')
        forms = ids(table[:10])
        check(len(set(forms))==10 and 0 not in forms, 'missing tabular digit')
        widths = {c['ax'] for ch,c in zip(NUMBERS,table) if ch in DIGITS}
        check(len(widths)==1 and min(widths)>0, f'unequal kerned digits {widths}')
        by_digit = dict(zip(DIGITS,forms))
        for ch,v in zip(NUMBERS,table):
            if ch in DIGITS:
                check(v['g']==by_digit[ch], f'inconsistent tabular digit {ch}')
        advances = [v['ax'] for v in table]
        for group in SETS:
            totals = []
            for sample in group:
                i = NUMBERS.index(sample)
                totals.append(sum(advances[i:i+len(sample)]))
            check(len(set(totals))==1, f'unequal widths {list(zip(group,totals))}')
        # Precedence is the font's choice. Report the result for inspection.
        result = ('superscripts' if ids(both)==ids(sups) else
                  'tabular' if ids(both)==forms else 'other '+str(ids(both)))
        return result, next(iter(widths))
    values = list(pool.map(instance,locations))
    results = sorted({result for result,_ in values})
    widths = [v for _,v in values]
    print(f'{path.name}: {len(values)} settings passed, digit advance '
          f'{min(widths)}–{max(widths)} units ({unit} per em), sups + tnum: {results}',flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true')
    args = parser.parse_args()
    grid = samples(args.full)
    with ThreadPoolExecutor(max_workers=4) as workers:
        for family,style in product(('Grotesk',),('','-Italic')):
            file=Path('Fonts', f'Tynecut{family}{style}-VF.ttf')
            if not file.exists():file=file.with_name(file.name.replace('-VF.', '[TCUT,opsz,wght].'))
            verify(file, grid, workers)
