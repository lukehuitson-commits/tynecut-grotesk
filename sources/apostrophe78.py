"""Study 78. Italic apostrophes. Apply to the compiled Study 77 fonts.
Adjustments are relative to Study 77 in thousandths of an em, in
Light, Regular, Bold and Black. No other punctuation changes.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.misc.roundTools import otRound
from kern76 import add_lookup,save
from italicspacing77 import groups,GRID,MODEL

ROWS={}
EXAMPLES={}
def row(key,sample,zero,mitre=None):
    EXAMPLES[key]=sample
    ROWS[key]=(zero,zero if mitre is None else mitre)
for q in "’'":
    def example(word):return word.replace("’",q)
    # The round shoulder leaves more room than an upright stem does.
    row('e'+q,example('We’re'),(-74,-70,-66,-60))
    row('n'+q,example('can’t'),(-54,-55,-53,-51))
    row('o'+q,example('Jo’s'),(-83,-79,-73,-69))
    row('u'+q,example('you’re'),(-19,-20,-17,-13))
    row('y'+q,example('they’re'),(-16,-15,-12,-9))
    row('I'+q,example('I’m'),(-12,-12,-10,-8))
    # The cut slopes away on the left shoulder of r and m.
    row(q+'r',example('We’re'),(-12,-10,-8,-6),(-16,-18,-19,-18))
    row(q+'m',example('I’m'),(-12,-10,-8,-6),(-16,-18,-19,-18))
    row(q+'s',example('there’s'),(-39,-36,-33,-29))
    row(q+'d',example('we’d'),(-60,-57,-52,-46))
    row(q+'l',example('we’ll'),(-9,-8,-7,-6))
    row(q+'v',example('we’ve'),(-5,-5,-4,-3),(-8,-9,-10,-10))
def values(pair,key=None):
    key=key or pair
    limit=1000
    if key[0]=='ê':limit=40
    if key[0] in 'ěĕëē' and key[1]=="'":limit=48
    if key[0] in 'ôőõ' and key[1]=="'":limit=60
    if key[1] in 'ŝš':limit=15
    return [max(ROWS[pair][a][w],-limit)*(8 if size else 6) for w,a,size in GRID]
def pairs(f,fam):
    result={}
    names=groups(f)
    for p in EXAMPLES:
        for l,x in names[p[0]]:
            for r,y in names[p[1]]:
                if y=='ř':continue
                result[l,r]=(p,x+y,values(p,x+y))
    return result
def build(fam,root=Path('Fonts'),src=Path('Fonts')):
    for style in ('','-Italic'):
        base='Tynecut'+fam+style+'-VF'
        f=TTFont(src/(base+'.ttf'))
        f.ensureDecompiled()
        assert f['name'].getDebugName(5)=='Version 1.077'
        if style:
            plan=pairs(f,fam)
            add_lookup(f,{k:list(zip(MODEL.supports,MODEL.getDeltas(v,round=otRound))) for k,(_,_,v) in plan.items()})
            print(fam,len(EXAMPLES),'base pairs,',len(plan),'including related forms')
        f['head'].fontRevision=1.078
        for rec in f['name'].names:
            if rec.nameID in (3,5):
                rec.string=rec.toUnicode().replace('1.077','1.078').encode(rec.getEncoding())
        save(f,root/base)
if __name__=='__main__':
    for family in ('Grotesk','Bridge'):build(family)
