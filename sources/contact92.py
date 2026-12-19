"""Check Tynecut cedilla and ogonek component joins in both variable styles.

Usage: python3 contact92.py Fonts [--full] [--all-formats] [--alternates]
Requires fontTools. The optional WOFF2 pass also requires brotli.
"""
from argparse import ArgumentParser
from collections import defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

LETTERS = 'ÇçŞşŢţĄąĘęĮįŲų'


class Scan(BasePen):
    """Intersect each nearly linear segment of a glyph with a horizontal line."""

    def __init__(self, glyphset, name):
        super().__init__(glyphset)
        # Anchor construction runs on 8,000-unit drawings. Independent
        # post-export checks sample the corresponding 2,000-unit location.
        self.upem = glyphset.font['head'].unitsPerEm
        assert self.upem in (2000, 8000)
        self.scan_limit = 1150 if self.upem == 8000 else 288
        self.edges = []
        self.vertical = []
        glyphset[name].draw(self)
        self.bottom = min(e[0] for e in self.edges)
        self.top = max(e[1] for e in self.edges)

    def _moveTo(self, pt):
        self.start = self.point = pt

    def _lineTo(self, pt):
        x0, y0 = self.point
        x1, y1 = self.point = pt
        if min(y0, y1) > self.scan_limit:
            return
        if x0 != x1:
            lo,hi = sorted((x0,x1))
            self.vertical.append((lo,hi,x0,y0,(y1-y0)/(x1-x0)))
        if y0 == y1:
            return
        if y0 > y1:
            x0, y0, x1, y1 = x1, y1, x0, y0
        self.edges.append((y0, y1, x0, (x1 - x0) / (y1 - y0)))

    def _qCurveToOne(self, pt1, pt2):
        pt0 = self.point
        if min(pt0[1], pt1[1], pt2[1]) > self.scan_limit:
            self.point = pt2
            return
        # Adaptive subdivision bounds the quadratic's distance from its
        # chord by 1/16,000 of the em on either axis.
        deviation = max(abs(a-2*b+c)/4 for a,b,c in zip(pt0,pt1,pt2))
        n = int((16000 / self.upem * deviation)**.5) + 1
        for j in range(1,n):
            t = j/n
            self._lineTo(tuple((1-t)**2*a+2*(1-t)*t*b+t*t*c
                               for a,b,c in zip(pt0,pt1,pt2)))
        self._lineTo(pt2)

    def _closePath(self):
        self._lineTo(self.start)

    def inner_edge(self,x):
        # Bottom bowl of c, s, C, S. Its second crossing is the inner edge.
        hits=sorted(y+(x-x0)*slope for lo,hi,x0,y,slope in self.vertical
                    if lo<=x<hi)
        return hits[1] if len(hits)>1 else self.scan_limit

    def runs(self, y, dx=0):
        hits = sorted(dx + x + (y-lo)*slope for lo,hi,x,slope in self.edges
                      if lo <= y < hi)
        assert len(hits)%2 == 0, (y, hits)
        return list(zip(hits[::2], hits[1::2]))


def check(path, full, alternates=False):
    font = TTFont(path)
    scale = font['head'].unitsPerEm / 2000
    cmap = font.getBestCmap()
    names = {ch:cmap[ord(ch)] for ch in LETTERS}
    if alternates:
        for ch in 'ĄĮŢ':
            for variant in font.getGlyphOrder():
                if variant.startswith(cmap[ord(ch)]+'.'):
                    names[ch + variant[len(cmap[ord(ch)]):]] = variant
    weights = [300,400,500,600,700,800,900]
    sizes = [7.5,10.5,15]
    angles = [0,14,28]
    if full:
        weights = [300,350,400,450,500,600,700,800,900]
        sizes = [7.5,8.25,9,9.75,10.5,12,13.5,15]
        angles = [0,14,21,28]
    contact = []
    protrusion = defaultdict(list)
    for key in product(weights, sizes, angles):
        gs = font.getGlyphSet(location=dict(zip(['wght','opsz','TCUT'], key)))
        @lru_cache(None)
        def get(name):
            return Scan(gs,name)
        for ch,name in names.items():
            glyph = gs[name]._getGlyphInstance()
            a,b = glyph.components
            base,mark = get(a.glyphName),get(b.glyphName)
            x,y = b.x-a.x, b.y-a.y
            top = y + mark.top
            # The join must have positive ink contact, rather than merely
            # touching at a corner. Sample the entire shared vertical range.
            lo = max(mark.bottom+y, base.bottom)
            step = int(3 * scale)
            peak = 0
            for row in range(max(0,int((top-lo)/step)+1)):
                h = top-.5-row*step
                ink = base.runs(h)
                for l,r in mark.runs(h-y,x):
                    for i,j in ink:
                        peak=max(peak,min(r,j)-max(l,i))
            contact.append((peak,ch,key))
            # A cedilla top must remain inside the lower curve. The ogonek
            # must never extend beyond the right edge of a or u's stem.
            h = top-.5
            intervals = base.runs(h)
            if ch in 'ÇçŞş':
                for l,r in mark.runs(h-y,x):
                    over=top-min(base.inner_edge(l+(r-l)*i/12) for i in range(13))
                    protrusion[ch].append((over,key))
            elif ch in 'ąų':
                edge=max((r for l,r in intervals),default=float('-inf'))
                protrusion[ch].append((max(r for l,r in mark.runs(h-y,x))-edge,key))
    # Numerical error includes sub-unit curve flattening and font rounding.
    bad = [(w,c,k) for c,vals in protrusion.items() for w,k in vals if w>.5*scale]
    gaps = [(d,c,k) for d,c,k in contact if d<2*scale]
    print(path.name, len(contact),'joins checked,', len(gaps),'missing or weak joins,',
          len(bad),'protrusions')
    print('  Narrowest peak contact %.1fu, %s %s' % min(contact))
    for ch,vals in sorted(protrusion.items()):
        v,k = max(vals)
        axis='y' if ch in 'ÇçŞş' else 'x'
        print('  %s  %+7.1fu maximum %s overhang at %s' % (ch,v,axis,k))
    if gaps:
        print('  Detached or weak joins',gaps[:5])
    font.close()
    return not (bad or gaps)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('fonts',type=Path)
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--all-formats',action='store_true')
    parser.add_argument('--alternates',action='store_true')
    args=parser.parse_args()
    files = sorted(args.fonts.glob('TynecutGrotesk*.ttf'))
    assert len(files)==2, 'Expected an upright and italic TTF'
    if args.all_formats:
        files += sorted(args.fonts.glob('TynecutGrotesk*.woff2'))
        assert len(files)==4,'Expected web and desktop fonts in both styles'
    results=[check(path,args.full,args.alternates) for path in files]
    raise SystemExit(0 if all(results) else 1)
