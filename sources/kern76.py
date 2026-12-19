"""Study 75. Black spacing, in thousandths of an em, and italic clearances.
Run after the upright and italic drawings have both been built.
"""
from pathlib import Path
import unicodedata,sys
from fontTools.ttLib import TTFont
from fontTools.varLib import builder as vb
from fontTools.otlLib import builder as ot
from fontTools.misc.roundTools import otRound
sys.path.insert(0,str(Path(__file__).resolve().parent/'source'))

# Black at TCUT 0 and 28. Only the inside of each pair changes.
PAIRS={
  'LL':('MULLET',-20,0), 'LE':('MULLET',-20,0),
  'ty':('tyne',-8,0), 'to':('to',-10,0), 'th':('thames',-10,0),
  'am':('thames',-5,0), 'at':('Gateshead',-12,-6), 'te':('Gateshead',-10,0),
  'ti':('tiger',-8,0), 'ig':('tiger',-6,-6), 'er':('tiger',-4,-4),
}
def families_of(f):
    chars={n:chr(cp) for cp,n in f.getBestCmap().items()}
    return {n:unicodedata.normalize('NFD',c)[0] for n,c in chars.items()}

def deltas(f,italic):
    letters=families_of(f)
    # The open dotless i has the same stem as i. Side carons and
    # overhanging accents retain their dedicated kerning on the right.
    letters['uni0131']='i'
    groups={}
    for n,c in letters.items():groups.setdefault(c,[]).append(n)
    plans={}
    for pair,(sample,straight,mitre) in PAIRS.items():
        for l in groups[pair[0]]:
            for r in groups[pair[1]]:
                if l in ('uni013D','uni0165') or (l,r)==('uni0163','uni012F'):continue
                # The italic a has a bowl on the left. Its shoulder
                # already sits closer to the stem of t at the high cut.
                a,b=straight,mitre
                if italic and pair=='at':a,b=-9,0
                if italic and pair in ('te','to'):a=-8
                plans[l,r]=(a,b)
    return plans

def add_lookup(f,plans):
    # Each column corresponds to one support region in this new lookup.
    axes=[a.axisTag for a in f['fvar'].axes]
    store=f['GDEF'].table.VarStore
    regs=store.VarRegionList
    regids=[]
    refs={}
    pairs={}
    positions={}
    bases={}
    for key,profile in plans.items():
        for support,amount in profile:
            if not amount:continue
            if not support:
                bases[key]=amount
                positions.setdefault(key,{})
                continue
            r=vb.buildVarRegion(support,axes)
            if r not in regs.Region:regs.Region.append(r)
            ri=regs.Region.index(r)
            if ri not in regids:regids.append(ri)
            row=positions.setdefault(key,{})
            row[ri]=row.get(ri,0)+amount
    if not positions:return
    for key,row in positions.items():
        vector=tuple(otRound(row.get(ri,0)) for ri in regids)
        idx=refs.setdefault(vector,len(refs))
        dev=vb.buildVarDevTable((len(store.VarData)<<16)|idx)
        pairs[key]=(ot.buildValue({'XAdvance':bases.get(key,0),'XAdvDevice':dev}),None)
    regs.RegionCount=len(regs.Region)
    store.VarData.append(vb.buildVarData(regids,list(refs)))
    store.VarDataCount=len(store.VarData)
    table=f['GPOS'].table
    feature=next(r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag=='kern')
    feature.LookupListIndex.append(len(table.LookupList.Lookup))
    feature.LookupCount=len(feature.LookupListIndex)
    table.LookupList.Lookup.append(ot.buildLookup(ot.buildPairPosGlyphs(pairs,f.getReverseGlyphMap())))
    table.LookupList.LookupCount=len(table.LookupList.Lookup)

def apply(f,italic,fam):
    f.ensureDecompiled()
    if not italic:
        for name in f['name'].names:
            if name.nameID in (3,5):
                name.string=name.toUnicode().replace('1.074','1.076').encode(name.getEncoding())
        f['head'].fontRevision=1.076
    black={'wght':(.6,1.,1.)}
    straight={**black,'TCUT':(-1.,-1.,0.)}
    plans={key:[(black,b*8),(straight,(a-b)*8)] for key,(a,b) in deltas(f,italic).items()}
    add_lookup(f,plans)
    if italic:
        from clearance75 import protect
        protect(f,fam,add_lookup)
def save(f,base):
    f.flavor=None
    f.save(str(base)+'.ttf')
    f.flavor='woff2'
    f.save(str(base)+'.woff2')

def finish(fam):
    from italic76 import draw
    stem='Tynecut'+fam
    source=Path('Fonts',stem+'-VF.ttf')
    f=TTFont(source)
    assert f['name'].getDebugName(5)=='Version 1.074'
    f.ensureDecompiled()
    from copy import deepcopy
    italic=deepcopy(f)
    draw(italic)
    apply(italic,True,fam)
    save(italic,Path('Fonts',stem+'-Italic-VF'))
    apply(f,False,fam)
    save(f,Path('Fonts',stem+'-VF'))
if __name__=='__main__':
    for fam in ('Grotesk','Bridge'):finish(fam)
