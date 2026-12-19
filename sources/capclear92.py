"""Measure A + a straight-sided capital in the actual shaped text.

python3 capclear92.py Fonts [--full] [--floor 40] [--details]
Requires fontTools and hb-shape. Units are 1/2000 em. Quadratics are
subdivided until the control polygon's error is below half a unit.
"""
import argparse, subprocess, json, unicodedata as ud
from functools import lru_cache
from itertools import product
from math import hypot, sqrt, ceil
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

RIGHT='BDEFHIKLMNPR'

class Edges(BasePen):
    def __init__(self,gs,n):
        super().__init__(gs)
        self.lines=[]
        gs[n].draw(self)
    def _moveTo(self,p):
        self.p=self.start=p
    def _lineTo(self,q):
        if self.p!=q:self.lines.append((self.p,q))
        self.p=q
    def _closePath(self):
        self._lineTo(self.start)
    def _qCurveToOne(self,c,b):
        a=self.p
        error=hypot(a[0]-2*c[0]+b[0],a[1]-2*c[1]+b[1])*.25
        count=max(1,ceil(sqrt(error*8)))
        for j in range(1,count):
            t=j/count;u=1-t
            self._lineTo((u*u*a[0]+2*t*u*c[0]+t*t*b[0],u*u*a[1]+2*t*u*c[1]+t*t*b[1]))
        self._lineTo(b)

def distance(p,a,b):
    x,y=p[0]-a[0],p[1]-a[1]
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=min(1,max(0,(x*dx+y*dy)/(dx*dx+dy*dy)))
    return hypot(x-dx*t,y-dy*t)

def side(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def edge_gap(a,b,c,d):
    if side(a,b,c)*side(a,b,d)<0 and side(c,d,a)*side(c,d,b)<0:
        return 0.
    return min(distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b))

def measure(font,path,loc,features):
    gs=font.getGlyphSet(location=loc)
    chars=[chr(c) for c in font.getBestCmap()]
    left=[c for c in chars if ud.normalize('NFD',c)[0]=='A']
    right=[c for c in chars if ud.normalize('NFD',c)[0] in RIGHT]
    combos=[''.join(t) for t in product(left,right)]
    @lru_cache(None)
    def edge(n):
        return Edges(gs,n).lines
    @lru_cache(None)
    def pieces(n):
        if font['glyf'][n].isComposite():
            return [(c.glyphName,c.x,c.y) for c in gs[n]._getGlyphInstance().components]
        return [(n,0,0)]
    @lru_cache(None)
    def bounds(n):
        return gs[n]._getGlyphInstance().coordinates.calcBounds()
    @lru_cache(None)
    def part_pair(a,b,x,y):
        l1,b1,r1,t1=bounds(a);l2,b2,r2,t2=bounds(b)
        # Start at the nearest facing vertices of each base.
        x1,y1=max((p for p,q in edge(a)),key=lambda p:p[0])
        x2,y2=min((p for p,q in edge(b)),key=lambda p:p[0])
        best=hypot(x2+x-x1,y2+y-y1)
        candidates=[((p[0]+x,p[1]+y),(q[0]+x,q[1]+y)) for p,q in edge(b) if min(p[0],q[0])+x<=r1+best]
        for p,q in edge(a):
            far=max(p[0],q[0])
            if far+best<l2+x:continue
            hi=max(p[1],q[1]);lo=min(p[1],q[1])
            for u,v in candidates:
                if min(u[0],v[0])-far>=best or min(u[1],v[1])-hi>=best or lo-max(u[1],v[1])>=best:continue
                best=min(best,edge_gap(p,q,u,v))
        return best

    @lru_cache(None)
    def pair(a,b,x,y):
        best=float('inf')
        for aa,ax,ay in pieces(a):
            l1,b1,r1,t1=bounds(aa)
            for bb,bx,by in pieces(b):
                l2,b2,r2,t2=bounds(bb)
                dx=x+bx-ax;dy=y+by-ay
                if l2+dx-r1>=best or b2+dy-t1>=best or b1-t2-dy>=best:continue
                best=min(best,part_pair(aa,bb,dx,dy))
        return best
    for feat in features:
        cmd=['hb-shape',str(path),'--no-clusters','-O','json','--features='+feat,
             '--variations='+','.join(k+'='+str(v) for k,v in loc.items())]
        out=subprocess.check_output(cmd,input='\n'.join(combos)+'\n',encoding='utf8').splitlines()
        assert len(out)==len(combos)
        for text,line in zip(combos,out):
            a,b=json.loads(line)
            assert a['g']!='.notdef' and b['g']!='.notdef'
            x=a['ax']+b['dx']-a['dx'];y=a['ay']+b['dy']-a['dy']
            sep=pair(a['g'],b['g'],x,y)
            yield sep,text,feat if feat else 'normal'

def run(path,args):
    with TTFont(path) as font:
        axis={a.axisTag:a.maxValue for a in font['fvar'].axes}
        cut='TCUT' if 'TCUT' in axis else 'SHRP'
        features=['','ss14,ss15,ss07','ss19','ss19,ss14,ss15,ss07']
        weights=[300,400,500,600,700,800,900]
        sizes=[7.5,15]
        angles=[0,axis[cut]]
        if args.full:
            sizes=[7.5,8.25,9,9.75,10.5,12,13.5,15]
            angles=[0,axis[cut]/2,axis[cut]*.75,axis[cut]]
            weights=[300,350,400,450,500,600,700,800,900]
        best={};n=0;issues=[]
        for w,o,t in product(weights,sizes,angles):
            row=list(measure(font,path,dict(wght=w,opsz=o,**{cut:t}),features))
            n+=len(row)
            for d,c,f in row:
                for group in ('all','alt' if f!='normal' else 'normal','accents' if not c.isascii() else 'plain','ss14' if 'ss14' in f and ud.normalize('NFD',c[1])[0]=='I' else 'other'):
                    best[group]=min(best.get(group,(1e9,)),(d,c,w,o,t,f))
                if d<args.floor:issues.append((d,c,w,o,t,f))
            if args.details:print(w,o,t,*(min((round(d),c) for d,c,f in row if ok(c,f)) for ok in (lambda c,f:f=='normal' and c=='AR',lambda c,f:f=='normal',lambda c,f:'ss14' in f and c[1]=='I',lambda c,f:True)),flush=True)
        print(path.name,n,'shaped pairs,',len(issues),'below',args.floor)
        for group in ('all','plain','normal','alt','accents','ss14'):
            print(group,round(best[group][0],1),*best[group][1:])
        if issues:print('first issues',sorted(issues)[:5])
        return not issues

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fonts',type=Path)
    p.add_argument('--floor',type=float,default=1)
    p.add_argument('--full',action='store_true')
    p.add_argument('--details',action='store_true')
    a=p.parse_args()
    files=sorted(a.fonts.glob('TynecutGrotesk*.ttf'))
    assert len(files)==2
    results=[run(f,a) for f in files]
    raise SystemExit(0 if all(results) else 1)
