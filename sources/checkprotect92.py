"""Check ink clearance over the x-height in selected accent contexts.
Run with python3 checkprotect92.py Fonts. Requires hb-shape and fontTools.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
from sys import argv
from fontTools.ttLib import TTFont
from stack92 import nfd,shape
from fontTools.pens.basePen import BasePen
class Scan(BasePen):
    def __init__(self,gs,name):
        super().__init__(gs)
        self.edges=[]
        gs[name].draw(self)
    def _moveTo(self,p):self.next=self.start=p
    def _lineTo(self,p):
        a,b=self.next,p
        self.next=p
        if a[1]==b[1]:return
        if a[1]>b[1]:a,b=b,a
        self.edges.append((a[0],a[1],b[1],(b[0]-a[0])/(b[1]-a[1])))
    def _qCurveToOne(self,c,b):
        a=self.next
        for i in range(1,21):
            t=i/20
            self._lineTo(tuple((1-t)**2*l+2*t*(1-t)*m+t*t*r for l,m,r in zip(a,c,b)))
    def _closePath(self):self._lineTo(self.start)
    def span(self,h,dx=0):
        xs=sorted(dx+x+(h-lo)*k for x,lo,hi,k in self.edges if lo<=h<hi)
        return list(zip(xs[::2],xs[1::2]))

PAIRS=('Tṙ','Tȳ','Tṽ','Tẽ','Tẑ','Yẽ','Tǭ','Yḝ','Tǐ','Jǐ','Jǰ')

def verify(path):
    lines=list(PAIRS)+[nfd(p) for p in PAIRS]
    worst={}
    count=0
    font=TTFont(path)
    for w,o,c in product([300,400,500,600,700,800,900],[7.5,12,15],[0,14,21,24,26,28]):
        gs=font.getGlyphSet(location=dict(wght=w,opsz=o,TCUT=c))
        @lru_cache(None)
        def scan(name):return Scan(gs,name)
        @lru_cache(None)
        def span(name,h):return scan(name).span(h)
        loc=f'wght={w},opsz={o},TCUT={c}'
        for features in ('','ss17'):
            samples=shape(path,lines,loc,features)
            for text in PAIRS:
                glyphs=samples[text]
                assert glyphs==samples[nfd(text)],(text,loc,features,'canonical mismatch')
                cap=glyphs[0]
                advance=cap['ax']
                gap=float('inf')
                for mark in glyphs[1:]:
                    hi=mark['yb']+mark['dy']
                    lo=hi+mark['h']
                    # The x-height overshoot stops below y=1050. Only
                    # measure the accent against the preceding capital.
                    for h in range(max(1050,lo)+1,min(hi,cap['yb']),2):
                        left=span(cap['g'],h)
                        right=span(mark['g'],h-mark['dy'])
                        if not left or not right:continue
                        gap=min(gap,advance+mark['dx']+right[0][0]-left[-1][1])
                    advance+=mark['ax']
                if gap==float('inf'):continue
                assert gap>0,(text,loc,features,gap)
                worst[text]=min(worst.get(text,float('inf')),gap)
                count+=1
    assert count>0, 'No upper-accent contacts tested'
    print(path.name,count,'clearance checks passed', {p:round(g,1) for p,g in worst.items()})

if __name__=='__main__':
    for path in sorted(Path(argv[1]).glob('*.ttf')):verify(path)
