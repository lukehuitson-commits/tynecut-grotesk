"""Check upright T in HarfBuzz at endpoints and intermediate axis values.
python3 testcontexts93.py Fonts [path/to/Study92/Fonts]
"""
import argparse,subprocess,json
from itertools import product
from pathlib import Path
from fontTools.ttLib import TTFont
from capclear92 import Edges
from ty93 import GROUPS, RELIEF
from unicodedata import normalize as norm
from functools import lru_cache

def run(folder,prior=None):
    filename='TynecutGrotesk-VF.ttf'
    file=folder/filename
    if not file.exists():file=file.with_name(file.name.replace('-VF.', '[TCUT,opsz,wght].'))
    font=TTFont(file)
    letters=''.join(GROUPS)
    marks=[chr(c) for c,n in font.getBestCmap().items() if font['GDEF'].table.GlyphClassDef.classDefs.get(n)==3]
    tests=['T']+['T'+c for c in letters]
    refs=sorted({'T'+chr(cp) for cp in font.getBestCmap() if chr(cp) not in letters and cp>=32 and cp!=127 and chr(cp).isalpha()}|{'T'+ch+m for ch,m in product(letters,marks)})
    refs=[r for r in refs if not any((r[1:]==seq or norm('NFD',r[1:])==seq) for _,seq in RELIEF)]
    rows=tests+refs
    def shapes(path,var,feat,lines):
        data=subprocess.check_output(['hb-shape',str(path),'--no-clusters','-O','json','--features='+feat,'--variations='+var],input='\n'.join(lines)+'\n',encoding='utf8')
        return [json.loads(line) for line in data.splitlines()]
    count,kept=0,0
    vert={};horiz={}
    for w,o,t in product((300,350,400,450,500,600,700,800,900),(7.5,8.25,9,9.75,10.5,12,13.5,15),(0,7,14,21,28)):
        loc=dict(wght=w,opsz=o,TCUT=t)
        var=','.join(k+'='+str(v) for k,v in loc.items())
        gs=font.getGlyphSet(location=loc)
        actual=shapes(file,var,'kern',rows if prior else tests)
        if prior:
            assert font["head"].unitsPerEm==8000,"Use FullPrecision when comparing Study 92"
            # Compare the same designs in Study 92 before its T changes.
            # Study 94 remaps Regular to 400 and the adjoining midpoints.
            old_weight={350:325,400:350,450:425}.get(w,w)
            old_var=var.replace(f'wght={w},',f'wght={old_weight},')
            before=shapes(prior/filename,old_var,'kern',rows)
            assert before[0]==actual[0]
            assert all(now[0]['ax']<then[0]['ax'] and now[1:]==then[1:] for now,then in zip(actual[1:len(tests)],before[1:len(tests)]))
            assert before[len(tests):]==actual[len(tests):],(var,[s for s,a,b in zip(rows,actual,before) if a!=b][len(tests)-1:][:5])
            kept+=len(refs)
            if w in (300,400,500,600,700,800,900) and t in (0,14,28) and o in (7.5,15):
                for feat in ['ss17','kern=0']:
                    assert shapes(file,var,feat,rows)==shapes(prior/filename,old_var,feat,rows)
                    kept+=len(rows)
        cap=Edges(gs,actual[0][0]['g'])
        pts=[p for p,q in cap.lines]
        em=font["head"].unitsPerEm
        stem=max(x for x,y in pts if y<em/4)
        bar=min(y for x,y in pts if y>em/4)
        for text,(a,b) in zip(tests[1:],actual[1:len(tests)]):
            pts=[p for p,q in Edges(gs,b['g']).lines]
            v=bar-max(y for x,y in pts)-b['dy']+a['dy']
            h=min(x for x,y in pts)+a['ax']+b['dx']-a['dx']-stem
            assert v>=179*em/8000 and h>=800*em/8000,(text,var,v,h)
            for k in ('all',text,'10px' if o==7.5 else 'other'):
                vert[k]=min(vert.get(k,(1e8,)),(v,text,var))
                horiz[k]=min(horiz.get(k,(1e8,)),(h,text,var))
            count+=1
        if t in (0,28) and o==15 and w in (400,900):
            offsets={text:a['ax']-actual[0][0]['ax'] for text,(a,b) in zip(tests[1:],actual[1:len(tests)])}
            print(var,offsets,flush=True)
    for k in vert:
        print(k,'min bar clearance',round(vert[k][0],1),vert[k][1:],'min stem gap',round(horiz[k][0],1),horiz[k][1:])
    print(count,'T pairs passed',kept,'unchanged contexts checked')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('prior',type=Path,nargs='?')
    args=ap.parse_args()
    run(args.folder,args.prior)
