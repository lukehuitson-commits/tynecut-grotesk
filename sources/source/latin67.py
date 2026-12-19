"""Tynecut Latin extension. Install on the finished, three-axis TTFont.
All inherited contours and positioning records stay in the original font.
"""
from copy import deepcopy
from collections import defaultdict
import unicodedata
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent, OVERLAP_COMPOUND
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.misc.roundTools import otRound
import superiors,accent_shapes

MARKS={0x300:'grave',0x301:'acute',0x302:'circumflex',0x303:'tilde',
       0x304:'macron',0x306:'breve',0x307:'dot',0x308:'dieresis',0x30a:'ring',
       0x30b:'hungarumlaut',0x30c:'caron',0x326:'comma',0x327:'cedilla',0x328:'ogonek'}
def repertoire():
    for code in [*range(0xc0,0x180),*range(0x218,0x21c),*range(0x1e80,0x1e86),
                 0x1ef2,0x1ef3,0x1ef8,0x1ef9]:
        seq=unicodedata.normalize('NFD',chr(code))
        if len(seq)==2 and seq[0].isascii() and ord(seq[1]) in MARKS:
            yield chr(code),seq[0],MARKS[ord(seq[1])]
LETTERS=list(repertoire())
def uni(c):return 'uni%04X'%ord(c)
REGIONS=[(-1.,-1.,0.),None,(0.,.6,1.),(.6,1.,1.)]
def add_feature(f,table,tag,lookup):
    layout=f[table].table
    index=len(layout.LookupList.Lookup)
    layout.LookupList.Lookup.append(lookup)
    layout.LookupList.LookupCount=index+1
    item=ot.FeatureRecord();item.FeatureTag=tag;item.Feature=ot.Feature()
    item.Feature.FeatureParams=None
    item.Feature.LookupListIndex=[index];item.Feature.LookupCount=1
    features=layout.FeatureList.FeatureRecord
    features.append(item);features.sort(key=lambda rec:rec.FeatureTag)
    layout.FeatureList.FeatureCount=len(features)
    for script in layout.ScriptList.ScriptRecord:
        lang=script.Script.DefaultLangSys
        lang.FeatureIndex=list(range(len(features)))
        lang.FeatureCount=len(features)

def widths(f,work):
    # The pre-existing base width map is left intact. Supplement the store
    # with variable widths for the ten optically adjusted superior digits.
    tab=f['HVAR'].table
    store=tab.VarStore
    regs=store.VarRegionList
    axes=[a.axisTag for a in f['fvar'].axes]
    items={};order=[]
    for glyph,data in work.items():
        if isinstance(data,str):
            tab.AdvWidthMap.mapping[glyph]=tab.AdvWidthMap.mapping[data]
            continue
        row={}
        for sup,d in (data or ()):
            reg=vb.buildVarRegion(sup,axes)
            if reg not in regs.Region:regs.Region.append(reg)
            ix=regs.Region.index(reg)
            if ix not in order:order.append(ix)
            row[ix]=row.get(ix,0)+int(d)
        items[glyph]=row
    regs.RegionCount=len(regs.Region)
    rows={}
    for glyph,row in items.items():
        record=tuple(row.get(j,0) for j in order)
        ind=rows.setdefault(record,len(rows))
        tab.AdvWidthMap.mapping[glyph]=len(store.VarData)<<16|ind
    store.VarData.append(vb.buildVarData(order,list(rows)))
    store.VarDataCount=len(store.VarData)

def dotless(f,register,letter,dest):
    src=uni(letter);g=deepcopy(f['glyf'][src])
    assert g.numberOfContours==2
    n=g.endPtsOfContours[0]+1
    g.numberOfContours=1
    g.endPtsOfContours=g.endPtsOfContours[:1]
    g.coordinates=type(g.coordinates)(g.coordinates[:n])
    g.flags=g.flags[:n]
    g.recalcBounds(f['glyf'])
    vs=[]
    for v in f['gvar'].variations[src]:
        pts=v.coordinates[:n]+v.coordinates[-4:]
        if any(x or y for x,y in pts):vs.append(TupleVariation(v.axes,pts))
    register(dest,uni(dest),g,(f['hmtx'][src][0],g.xMin),vs,src)

def accent(register,shape,narrow=False,character=None):
    name=uni(character) if character else 'accent.'+shape+('.narrow' if narrow else '')
    masters=[accent_shapes.draw(shape,i,narrow) for i in range(4)]
    gl=masters[1];gl.recalcBounds(None)
    vs=[]
    for i,region in enumerate(REGIONS):
        if region is None:continue
        g=masters[i]
        assert g.endPtsOfContours==gl.endPtsOfContours and g.flags==gl.flags,shape
        vs.append(TupleVariation({'wght':region},list(g.coordinates-gl.coordinates)+[(0,0)]*4))
    register(character,name,gl,(0,gl.xMin),vs,None)
    return name

def placement(base,shape,width,narrow,ys):
    """Final design units relative to the letter origin, before scaling."""
    x=width/2
    if base in 'j':x+=35
    if base in 'L' and shape=='acute':x=width*.2
    if base=='r' and shape in ('caron','acute'):x-=16
    if base=='g' and shape=='cedilla':shape='turncomma'
    if base in 'ďľťĽ':raise ValueError('expected decomposed base')
    if shape=='caron' and base in 'dltL':
        return ('sidecaron',width+(58 if base!='L' else -width*.38),752 if base.islower() else 705,
                167 if base!='L' else 0)
    if shape=='cedilla' and base in 'GKLNRklnr':shape='comma'
    if shape=='comma':
        if base=='r':x=108
        if base=='t':x=width*.70
        return shape,x,-59,0
    if shape=='cedilla':
        if base=='t':x=width*.70
        return shape,x,23 if base!='T' else 35,0
    if shape=='ogonek':
        x={'a':width-102, 'u':width-102,'U':width*.655,'A':width-130,'e':width*.69,
           'E':width-126,'I':width-145 if not narrow else width/2,'i':width/2}[base]
        return shape,x,39 if base in 'aiuA' or (base=='I' and narrow) else 24,0
    bottom=766 if base.isupper() else (811 if base in 'hl' else 578)
    if shape=='ring':bottom-=14
    elif shape in ('dot','dieresis'):bottom+=12
    elif shape=='macron':bottom+=16
    return shape,x,bottom,0

def composite(f,register,c,letter,shape,base,alt,marks):
    g=f['glyf'][base]
    advance=f['hmtx'][base][0]
    narrow=letter in 'ijlI' and advance<8*340
    actual,x,y,extra=placement(letter,shape,advance/8,narrow,g.yMax)
    mark=marks.get((actual,narrow),marks[actual,False])
    name=uni(c)+('.alt' if alt else '')
    gl=Glyph();gl.numberOfContours=-1;gl.components=[]
    for glyph,dx,dy in ((base,0,0),(mark,otRound(x*8),otRound(y*8))):
        comp=GlyphComponent();comp.glyphName=glyph;comp.x=dx;comp.y=dy
        comp.flags=OVERLAP_COMPOUND if actual in ('cedilla','ogonek') and not gl.components else 0
        gl.components.append(comp)
    gl.recalcBounds(f['glyf'])
    vs=[]
    for v in f['gvar'].variations[base]:
        # Keep each mark over the live variable base. The optical-size
        # terms add different amounts to the two sides of some glyphs.
        delta=v.coordinates[-3][0]
        dx=otRound(delta*.5)
        if set(v.axes)=={'opsz'}:dx=v.coordinates[0][0]
        if actual=='sidecaron' and letter!='L':dx=delta
        if actual=='ogonek' and (letter in 'uaAE' or (letter=='I' and not narrow)):dx=delta
        if v.axes.keys()=={'wght'}:
            peak=v.axes['wght'][1]
            ix=0 if peak<0 else 2 if peak<.9 else 3
            if letter=='j':dx+=8*[-2,0,3,6][ix]
            if letter in 'rL' and (actual=='comma' or actual=='acute' and letter=='L'):
                dx=8*[-11,0,11,22][ix]
            if actual=='ogonek' and letter in 'auA':
                dx+=8*[10,0,-10,-23][ix]
        if dx or delta:
            vs.append(TupleVariation(v.axes,[(0,0),(dx,0)]+v.coordinates[-4:]))
    register(None if alt else c,name,gl,(advance+8*extra,gl.xMin),vs,base)
    return name

def add_mark_anchors(f,marks,letters):
    # Precomposed glyphs cover standard Latin sequences. For other uses
    # of the combining signs supply real mark-to-base attachment anchors.
    bb={};mm={};cmap=f.getBestCmap()
    for code,kind in MARKS.items():
        cl={'cedilla':1,'ogonek':2,'comma':3}.get(kind,0)
        mm[marks[kind,False]]=(cl,otl.buildAnchor(0,0))
    for name,letter in letters.items():
        gl=f['glyf'][name]
        centre=round(f['hmtx'][name][0]*.5)
        if letter=='j':centre+=280
        top=max(gl.yMax+455,8*(766 if letter.isupper() else 578))
        bb[name]={0:otl.buildAnchor(centre,top),1:otl.buildAnchor(centre,gl.yMin+200),
                  2:otl.buildAnchor(centre+round((gl.xMax-gl.xMin)*.29),gl.yMin+305),
                  3:otl.buildAnchor(centre,gl.yMin-400)}
    marklookup=otl.buildLookup([otl.buildMarkBasePosSubtable(mm,bb,f.getReverseGlyphMap())])
    add_feature(f,'GPOS','mark',marklookup)
    gd=f['GDEF'].table
    gd.GlyphClassDef=ot.ClassDef()
    gd.GlyphClassDef.classDefs={**{s:1 for s in bb},**{s:3 for s in mm}}

def add_kerning(f,inherit):
    # Copy lookup values, including variation references, for the accented
    # letters and their alternate drawings. Only accent conflicts need relief.
    look=f['GPOS'].table.LookupList.Lookup[0]
    orig={(a,r.SecondGlyph):(r.Value1,r.Value2) for st in look.SubTable
          for a,ps in zip(st.Coverage.glyphs,st.PairSet) for r in ps.PairValueRecord}
    # Letters with two different parents inherit each exposed side separately.
    left=defaultdict(list);right=defaultdict(list)
    for new,base in inherit.items():
        l,r=base if isinstance(base,tuple) else (base,base)
        left[l].append(new);right[r].append(new)
    pairs={}
    for (x,y),data in orig.items():
        for l in [x]+right[x]:
            for r in [y]+left[y]:
                if (l,r)!=(x,y):pairs[l,r]=data
    look.SubTable.extend(otl.buildPairPosGlyphs(pairs,f.getReverseGlyphMap()))
    look.SubTableCount=len(look.SubTable)

def protect(f):
    """Apply a second, additive kern lookup only where a mark needs space."""
    import clearance67,clearance68
    from fontTools.varLib.models import VariationModel
    preset=(clearance67.Bridge+clearance68.Bridge if 'Bridge' in f['name'].getDebugName(1)
            else clearance67.Grotesk+clearance68.Grotesk)
    model=VariationModel([dict(wght=w,TCUT=a) for w in (-1.,0.,.6,1.)
                          for a in (-1.,-.5,-.25,0.)],axisOrder=['wght','TCUT'])
    store=f['GDEF'].table.VarStore
    axes=[a.axisTag for a in f['fvar'].axes]
    regs=store.VarRegionList
    indexes=[]
    for support in model.supports[1:]:
        region=vb.buildVarRegion(support,axes)
        if region not in regs.Region:regs.Region.append(region)
        indexes.append(regs.Region.index(region))
    regs.RegionCount=len(regs.Region)
    data={};pairs={}
    def key(c):
        if len(c)==1:return f.getBestCmap()[ord(c)]
        if c.endswith('*'):return uni(c[0])+'.alt'
        return c
    for amounts,group in preset:
        base,*delta=model.getDeltas([v*8 for v in amounts],round=otRound)
        value=dict(XAdvance=base)
        if any(delta):
            row=data.setdefault(tuple(delta),len(data))
            value['XAdvDevice']=vb.buildVarDevTable(len(store.VarData)<<16 | row)
        for left,right in group:
            pair=(key(left),key(right))
            assert pair not in pairs
            pairs[pair]=(otl.buildValue(value),None)
    store.VarData.append(vb.buildVarData(indexes,list(data)))
    store.VarDataCount=len(store.VarData)
    layout=f['GPOS'].table
    kern=next(r.Feature for r in layout.FeatureList.FeatureRecord if r.FeatureTag=='kern')
    kern.LookupListIndex.append(len(layout.LookupList.Lookup))
    kern.LookupCount=len(kern.LookupListIndex)
    layout.LookupList.Lookup.append(otl.buildLookup(otl.buildPairPosGlyphs(pairs,f.getReverseGlyphMap())))
    layout.LookupList.LookupCount=len(layout.LookupList.Lookup)


def extend(f):
    f.ensureDecompiled()
    glyphs=f['glyf']; metrics=f['hmtx'].metrics;gvar=f['gvar'].variations
    order=list(f.getGlyphOrder())
    extras={}; cmap={}; inherit={}
    def register(c,name,g,metric,variations,width):
        assert name not in metrics,name
        glyphs[name]=g;metrics[name]=metric;gvar[name]=variations
        order.append(name);extras[name]=width
        if c is not None:cmap[ord(c)]=name
    marks={}
    for code,shape in MARKS.items():
        marks[shape,False]=accent(register,shape,False,chr(code))
    for shape in ('sidecaron','turncomma'):marks[shape,False]=accent(register,shape)
    for shape in ('acute','grave','macron','circumflex','breve','tilde','dieresis'):
        marks[shape,True]=accent(register,shape,True)
    for letter,dest in [('i','ı'),('j','ȷ')]:
        dotless(f,register,letter,dest);inherit[uni(dest)]=uni(letter)
    superiors.add(f,register)
    gs=f['GSUB'].table
    substitutions={base:(st,to) for lookup in gs.LookupList.Lookup for st in lookup.SubTable for base,to in st.mapping.items()}
    letters={uni(c):c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzıȷ'}
    for base,(st,to) in substitutions.items():letters[to]=letters[base]
    for c,letter,shape in LETTERS:
        key=uni(letter)
        base=key
        if letter in 'ij' and shape!='ogonek':base=uni('ı' if letter=='i' else 'ȷ')
        new=composite(f,register,c,letter,shape,base,False,marks)
        letters[new]=letter
        inherit[new]=key
        if key in substitutions:
            st,to=substitutions[key]
            alt=composite(f,register,c,letter,shape,to,True,marks)
            st.mapping[new]=alt
            inherit[alt]=to;letters[alt]=letter
    import latin68
    latin68.add(f,register,inherit,letters)
    f.setGlyphOrder(order)
    for sub in f['cmap'].tables:
        if sub.isUnicode():sub.cmap.update(cmap)
    widths(f,extras)
    f['maxp'].numGlyphs=len(order)
    f['OS/2'].usWinAscent=max(7960,f['OS/2'].usWinAscent)
    f['OS/2'].usWinDescent=max(2150,f['OS/2'].usWinDescent)
    f['OS/2'].recalcUnicodeRanges(f)
    sub=otl.buildSingleSubstSubtable({uni(str(i)):uni(digit) for i,digit in enumerate(superiors.DIGITS)})
    add_feature(f,'GSUB','sups',otl.buildLookup([sub]))
    add_kerning(f,inherit)
    protect(f)
    add_mark_anchors(f,marks,letters)
