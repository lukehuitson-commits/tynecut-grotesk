"""Tynecut Study 77. Paired spacing in the two italic faces.
Run after kern76.py. Offsets in thousandths of an em relative to Study 76.
Each row gives the four weights at 0 and 28 degrees. The optical axis
eases inward adjustments for text sizes. No outlines or widths change.
"""
from pathlib import Path
from unicodedata import normalize
from fontTools.ttLib import TTFont
from fontTools.varLib.models import VariationModel
from fontTools.misc.roundTools import otRound
from kern76 import add_lookup,save

WEIGHTS=(300,400,700,900)
ROWS={}
EXAMPLES={}
def row(examples,zero,mitre=None):
    def expand(q):return (q,)*4 if isinstance(q,int) else q
    for pair,word in examples.items():
        assert len(pair)==2 and pair in word and pair not in ROWS,(pair,word)
        ROWS[pair]=(expand(zero),expand(zero if mitre is None else mitre))
        EXAMPLES[pair]=word

# The new single-storey bowl shares the left profile of d and q.
# Set the diagonals against that bowl and balance the two sides of AVA.
row({'ka':'kayak','xa':'example'},-34)
row({'Ka':'Kate','Xa':'Xavier'},-20)
row({'Aa':'Aaron'},-15)
row({'La':'Lake'},-11)
row({'Ya':'Yard'},-8)
row({'Ta':'Taxi'},(-12,-12,-10,-5))
row({'VA':'LAVA','YA':'ROYAL'},-12)
# The Black a now ends in a mitred vertical beside an incoming diagonal.
row({'av':'navy','ay':'Quayside'},(0,0,3,9),0)
row({'aw':'dawn'},(0,0,2,5),0)

# Adjacent f bars have a different fit than a bar next to a bowl.
row({'of':'coffee','ef':'effort','pf':'helpful','bf':'subfield'},(-5,-4,-3,0),(-8,-10,-12,-14))
row({'ff':'affair','ft':'after'},(-4,-5,-7,-8),(-4,-6,-9,-12))
row({'fi':'fine'},-4)
row({'fa':'fair','fe':'ferry','fo':'forty','fc':'offcut','fd':'serfdom','fg':'Afghan','fq':'Ofqual'},0,(0,3,8,13))
row({'fr':'fresh','fl':'flight'},0,(0,2,4,6))
row({'rt':'art','rf':'surf'},0,(3,6,8,10))
row({'df':'mindful','if':'life','lf':'selfish','uf':'puffin'},0,(0,3,6,10))

# Stops sit under the shoulder of r and the crossbar of f.
row({'f.':'cliff.','f,':'if,','f…':'off…'},(-30,-32,-35,-38))
row({'r.':'river.','r,':'far,','r…':'ever…'},(-24,-26,-30,-34))
row({'y.':'bay.','y,':'grey,','y…':'away…'},-12)
row({'f-':'off-peak'},-22)
row({'r-':'air-tight'},-14)
# Curly and plain apostrophes follow the same contractions.
for mark in ('’',"'"):
    for left,word,change in [('t','it’s',-18),('e','we’re',-14),('n','can’t',-12),('r','river’s',-10)]:
        row({left+mark:word.replace('’',mark)},change)
    for right,word,change in [('d','I’d',-15),('m','I’m',-10),('r','you’re',-10),('s','Tyne’s',-8)]:
        row({mark+right:word.replace('’',mark)},change)
for left,word,change in [('t','“light”',-18),('e','“Tyne”',-14),('n','“iron”',-12),('r','“river”',-10)]:
    row({left+'”':word},change)
row({'‘A':'‘After’','“A':'“After”'},-18)
row({'(a':'(art)','(o':'(off)','(c':'(city)','e)':'(Tyne)','o)':'(echo)','c)':'(public)'},-16)

GRID=[(i,a,s) for i in range(4) for a in (0,1) for s in (0,1)]
MODEL=VariationModel([dict(wght=(WEIGHTS[i]-400)/(100 if i==0 else 500),TCUT=a-1,opsz=s-1)
                      for i,a,s in GRID],axisOrder=['wght','TCUT','opsz'])
def values(pair):
    result=[]
    for i,a,s in GRID:
        n=ROWS[pair][a][i]
        # Scaled to 8000 units per em. At 10px, keep an extra quarter
        # of the inward correction as clearance for antialiasing.
        result.append(n*(6 if s==0 and n<0 else 8))
    return result

def groups(f):
    chars={g:chr(c) for c,g in f.getBestCmap().items()}
    result={}
    for g in f.getGlyphOrder():
        c=chars.get(g)
        if c is None and g.startswith('uni') and '.' in g:
            c=chr(int(g[3:7],16))
        if c is None:continue
        base=normalize('NFD',c)[0]
        # The dotless i keeps the same body. Preserve side carons,
        # which already have their own compensation at the right.
        if base=='ı':base='i'
        result.setdefault(base,[]).append((g,c))
    return result
def pairs(f,family):
    table=groups(f)
    plans={}
    for pair in ROWS:
        for left,lc in table[pair[0]]:
            for right,rc in table[pair[1]]:
                if lc in 'ľĽďť':continue
                # The caron on ř rises into the preceding apostrophe.
                if lc in "’'" and rc=='ř':continue
                key=left,right
                assert key not in plans
                plans[key]=(pair,lc+rc,values(pair))
    return plans
def build(family,root=Path('Fonts'),src=Path('Fonts')):
    for style in ('','-Italic'):
        stem='Tynecut'+family+style+'-VF'
        f=TTFont(src/(stem+'.ttf'))
        f.ensureDecompiled()
        assert f['name'].getDebugName(5)=='Version 1.076'
        if style:
            plans=pairs(f,family)
            shifts={k:list(zip(MODEL.supports,MODEL.getDeltas(v,round=otRound))) for k,(_,_,v) in plans.items()}
            add_lookup(f,shifts)
            print(family,len(EXAMPLES),'base pairs,',len(shifts),'with accents and alternates')
        f['head'].fontRevision=1.077
        for n in f['name'].names:
            if n.nameID in (3,5):
                n.string=n.toUnicode().replace('1.076','1.077').encode(n.getEncoding())
        save(f,root/stem)
if __name__=='__main__':
    for family in ('Grotesk','Bridge'):build(family)
