"""A before a straight left stem. Offsets in Tynecut's 8000-unit em."""
from itertools import product
from unicodedata import normalize
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.misc.roundTools import otRound
from fontTools.varLib.models import VariationModel
from core90 import grid
from family90 import append_rows,support_key
from accents92 import register

STEMS='BDEFHIKLMNPR'
WEIGHTS=(300,350,500,700,900)
# Keep space at the foot at black weights, especially with flat terminals.
# The smaller optical cut retains more room. The same class covers accented
# forms, Straight A and H, Keel K and Beam I, with relief for the ogonek.
CUTS={
    False:{0:(184,208,228,250,230),28:(192,224,256,304,340)},
    True: {0:(212,236,256,284,248),28:(232,264,288,352,380)}
}
# An additional display adjustment for the wider gaps at light weights.
# The 10px optical cut keeps the original table, the Black needs no extra.
DISPLAY={
    False:{0:(124,124,96,40,0),28:(144,144,120,56,0)},
    True: {0:(136,136,108,48,0),28:(160,160,128,64,0)}
}
CAPSPACE=80

def classes(f):
    upper={}
    for cp,n in f.getBestCmap().items():
        c=chr(cp)
        if c.isupper():upper[n]=normalize('NFD',c)[0]
    for n in f.getGlyphOrder():
        root,sep,_=n.partition('.')
        if sep and root in upper:upper[n]=upper[root]
    return upper

def apply(f):
    letters=classes(f)
    left=tuple(n for n,c in letters.items() if c=='A')
    special=f.getBestCmap()[ord('Į')]
    right=tuple(n for n,c in letters.items() if c in STEMS and n!=special)
    assert left and right and special in letters
    italic=bool(f['post'].italicAngle)
    profile=CUTS[italic]
    locations=list(product(WEIGHTS,(28,0),(15,7.5)))
    model=VariationModel([grid(f,p) for p in locations],axisOrder=['wght','TCUT','opsz'])
    rows={};bases={}
    for group in (right,(special,)):
        vals=[]
        for w,cut,o in locations:
            amount=profile[cut][WEIGHTS.index(w)]
            if o==15 and group!=(special,):amount+=DISPLAY[italic][cut][WEIGHTS.index(w)]
            if group==(special,):amount=min(amount,196)
            vals.append(-otRound(amount*(.84 if o==7.5 else 1.0)))
        deltas=model.getDeltas(vals,round=otRound)
        bases[group]=deltas[0]
        rows[group]={support_key(s):v for s,v in zip(model.supports[1:],deltas[1:]) if v}
    ids=append_rows(f,'GDEF',rows)
    mapping={(left,group):(otl.buildValue({'XAdvance':bases[group],
             'XAdvDevice':vb.buildVarDevTable(ids[group])}),None) for group in rows}
    reverse=f.getReverseGlyphMap()
    sub=otl.buildPairPosClassesSubtable(mapping,reverse)
    table=f['GPOS'].table
    kern,=[r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag=='kern']
    kern.LookupListIndex.append(len(table.LookupList.Lookup))
    kern.LookupCount+=1
    table.LookupList.Lookup.append(otl.buildLookup([sub],flags=otl.LOOKUP_FLAG_IGNORE_MARKS))
    table.LookupList.LookupCount+=1
    # Optional spacing belongs in cpsp so no automatic tracking affects
    # mixed-case copy, punctuation, or figures. Split the extra space evenly.
    extra=otl.buildValue({'XPlacement':CAPSPACE//2,'XAdvance':CAPSPACE})
    register(f,'GPOS','cpsp',[otl.buildLookup(otl.buildSinglePos(dict.fromkeys(letters,extra),reverse))])
