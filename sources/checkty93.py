"""Check the ink gap of upright T plus lowercase in shaped Tynecut text.
Run python3 checkty93.py Fonts [--full] [--csv file.csv]. Requires fontTools,
hb-shape and the sibling capclear92.py. All values are in 1/2000 em units.
"""
import argparse, csv, json, subprocess, unicodedata as ud
from functools import lru_cache
from itertools import product
from math import hypot
from pathlib import Path
from fontTools.ttLib import TTFont
from capclear92 import Edges, edge_gap

PLAIN='aceosuyrwv'
def nfd(s):return ud.normalize('NFD',s)

def check(path,loc,forms):
    f,filename=path
    gs=f.getGlyphSet(location=loc)
    @lru_cache(None)
    def edges(n):return Edges(gs,n).lines
    @lru_cache(None)
    def gap(cap,n,x,y):
        # Starting estimate uses T's farthest forward point. Visit nearby
        # segments first and skip pairs whose boxes cannot improve the gap.
        tf=edges(cap)
        tip=max((a for a,b in tf),key=lambda a:a[0])
        samples=[]
        first=1e10
        for (ax,ay),(bx,by) in edges(n):
            ax+=x;ay+=y;bx+=x;by+=y
            samples.append((min(ax,bx),min(ay,by),max(ay,by),(ax,ay),(bx,by)))
            first=min(first,hypot(ax-tip[0],ay-tip[1]))
        best=first
        for a,b in sorted(tf,key=lambda e:-max(e[0][0],e[1][0])):
            r=max(a[0],b[0]);lo=min(a[1],b[1]);hi=max(a[1],b[1])
            for l,bottom,top,c,d in samples:
                if l-r>=best or bottom-hi>=best or lo-top>=best:continue
                best=min(best,edge_gap(a,b,c,d))
                if best<.01:return 0.
        # Also catch any marks fully enclosed by the crossbar.
        for i,(_,_,_,c,_) in enumerate(samples):
            if i and samples[i-1][-1]==c:continue
            if c[0]>tip[0]:continue
            if sum(1 for a,b in tf if (a[1]>c[1])!=(b[1]>c[1]) and
                   a[0]+(c[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])>c[0])%2:return 0.
        return best
    lines=['T']+['T'+c for c in forms]+['T'+nfd(c) for c in forms if nfd(c)!=c]
    for feat in ['normal','ss17']:
        cmd=['hb-shape',str(filename),'--no-clusters','-O','json','--features='+('' if feat=='normal' else feat),
             '--variations='+','.join(k+'='+str(v) for k,v in loc.items())]
        out=subprocess.check_output(cmd,input='\n'.join(lines)+'\n',encoding='utf8').splitlines()
        assert len(out)==len(lines)
        data={s:json.loads(row) for s,row in zip(lines,out)}
        bare=data['T'][0]
        for c in forms:
            shaped=data['T'+c]
            assert shaped==data['T'+nfd(c)],('NFD mismatch',c,loc,feat)
            a=shaped[0]
            assert a['g']==bare['g'] and all(b['g']!='.notdef' for b in shaped)
            x=a['ax']-a['dx'];y=a['ay']-a['dy'];best=1e10
            for b in shaped[1:]:
                best=min(best,gap(a['g'],b['g'],x+b['dx'],y+b['dy']))
                x+=b['ax'];y+=b['ay']
            kern=a['ax']+shaped[1]['dx']-a['dx']-bare['ax']
            yield ('T'+c,feat,kern,round(best,2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--full',action='store_true')
    p.add_argument('--csv',type=Path)
    p.add_argument('--floor',type=float,default=1)
    p.add_argument('--plain',action='store_true')
    a=p.parse_args()
    fn=a.folder/'TynecutGrotesk-VF.ttf'
    if not fn.exists():fn=fn.with_name(fn.name.replace('-VF.', '[TCUT,opsz,wght].'))
    f=TTFont(fn)
    chars=set(map(chr,f.getBestCmap()))
    forms=list(PLAIN)
    if not a.plain:forms.extend(c for c in map(chr,range(128,0x2500))
            if ud.name(c,'').startswith('LATIN') and nfd(c)[0] in PLAIN and set(nfd(c))<=chars)
    print(fn,len(forms),'Latin pairs per configuration',flush=True)
    rows=[]
    sizes=(7.5,8.25,9,9.75,10.5,12,13.5,15) if a.full else (7.5,10.5,15)
    cuts=(0,7,14,21,24,26,28) if a.full else (0,14,28)
    weights=(300,400,500,600,700,800,900)
    for w,o,t in product(weights,sizes,cuts):
        loc=dict(wght=w,opsz=o,TCUT=t)
        rows.extend((w,o,t,*row) for row in check((f,fn),loc,forms))
    if a.csv:
        with a.csv.open('w') as stream:
            wr=csv.writer(stream);wr.writerow(['weight','opsz','TCUT','pair','T form','kern','ink gap'])
            wr.writerows(rows)
    bad=[r for r in rows if r[-1]<a.floor]
    print(len(rows),'shaped pairs,',len(bad),'below',a.floor)
    for feat in ('normal','ss17'):
        for group in ['plain','accents']:
            subset=[r for r in rows if r[4]==feat and r[3].isascii()==(group=='plain')]
            if subset:
                worst=min(subset,key=lambda r:r[-1])
                print(feat,group,'min clearance',worst[-1],worst[3],'at',worst[:3])
        for w in (400,900):
            print(feat,w,'28° display kern/gap',' '.join('%s %+d/%g'%(r[3],r[5],r[6]) for r in rows if r[:3]==(w,15,28) and r[4]==feat and r[3].isascii()))
    if bad:print('Affected',sorted(set(r[3] for r in bad)),sorted(bad,key=lambda r:r[-1])[:4])
    return int(bool(bad))
if __name__=='__main__':raise SystemExit(main())
