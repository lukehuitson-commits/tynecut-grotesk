"""Render the baseline-aligned weight and glyph specimens.

Run from any directory with Python 3, fontTools, system HarfBuzz and Inkscape:
    python3 sources/render_specimens.py

Outlines and OpenType positioning come from the checked-in upright font.
Text uses fixed font baselines; its vertical ink bounds never affect placement.
"""
from pathlib import Path
import argparse
import subprocess
import tempfile

from font_svg import FontSVG


ROOT = Path(__file__).resolve().parents[1]
YELLOW = '#ffcf00'
GREEN = '#063b33'
WEIGHTS = [
    ('Gateshead Millennium', 'Light', 300),
    ('Queen Elizabeth II', 'Regular', 500),
    ('King Edward VII', 'Medium', 500),
    ('High Level', 'SemiBold', 600),
    ('Redheugh', 'Bold', 700),
    ('Swing', 'ExtraBold', 800),
    ('Tyne', 'Black', 900),
]
GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789£€ÆŒØß@?!%#&•'
ALTERNATES = {'I': 'ss14', 'K': 'ss15', 'T': 'ss17', 'X': 'ss16', '•': 'ss18'}


def document(parts):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1920" '
            'height="960" viewBox="0 0 1920 960">'
            f'<rect width="1920" height="960" fill="{YELLOW}"/>'
            f'<g fill="{GREEN}">' + ''.join(parts) + '</g></svg>')


def weights(font):
    parts = []
    for row, (sample, label, weight) in enumerate(WEIGHTS):
        sample_bounds = font.text_bounds(sample, 88, weight)
        label_bounds = font.text_bounds(label, 44, 450)
        # Leave comparable space above ascenders and below the g descenders.
        parts.append(font.paths(sample, 88, 81 - sample_bounds[0],
                                127 + row * 126, weight))
        parts.append(font.paths(label, 44, 1839 - label_bounds[2],
                                106 + row * 126, 450))
        if row < len(WEIGHTS) - 1:
            parts.append(f'<rect x="81" y="{163 + row * 126}" '
                         'width="1758" height="4"/>')
    return document(parts)


def grid(font):
    parts = []
    assert len(GLYPHS) == 75
    for index, character in enumerate(GLYPHS):
        row, column = divmod(index, 15)
        x, y = 81 + column * 118, 81 + row * 162
        highlighted = character in 'AHIKTX'
        parts.append(f'<rect x="{x}" y="{y}" width="106" height="150"/>')
        if not highlighted:
            parts.append(f'<rect x="{x + 3}" y="{y + 3}" width="100" '
                         f'height="144" fill="{YELLOW}"/>')
        features = {ALTERNATES[character]: 1} if character in ALTERNATES else None
        size = 74 if character in 'WÆŒ@' else 88
        weight = 600 if highlighted else 500
        parts.append(font.paths(character, size, x + 53, 187 + row * 162,
                                weight=weight, features=features, ink_center=True,
                                fill=YELLOW if highlighted else GREEN))
    return document(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path,
                        default=ROOT / 'documentation/article')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    font = FontSVG(ROOT / 'fonts/ttf/TynecutGrotesk[SHRP,opsz,wght].ttf')
    try:
        with tempfile.TemporaryDirectory(prefix='tynecut-specimens-') as temporary:
            for name, contents in [('04-seven-bridges', weights(font)),
                                   ('06-glyphs', grid(font))]:
                svg = Path(temporary) / f'{name}.svg'
                svg.write_text(contents, encoding='utf-8')
                target = args.output_dir / f'{name}.png'
                subprocess.run(['inkscape', str(svg), '--export-type=png',
                                f'--export-filename={target}',
                                '--export-width=1920', '--export-height=960'],
                               check=True, capture_output=True)
                print(target)
    finally:
        font.close()


if __name__ == '__main__':
    main()
