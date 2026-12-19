"""Tynecut Grotesk. Variable mark, mkmk and contextual soft-dotted forms.
The drawing grid is 8000 upem. Preserve the two original mark origins,
including the negative x offset of sheared marks in the italic.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import product
from math import tan,radians
from pathlib import Path
from copy import deepcopy
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.varLib.models import VariationModel
from fontTools.misc.roundTools import otRound as rnd
from core90 import WEIGHTS,grid
from shoulder90 import SIZES
from family90 import append_rows,support_key
from kern76 import save
from contact92 import Scan

# Use the existing horizontal reference of the first drawn accent. These
# components already account for asymmetric sidebearings and letter widths.
ABOVE = (0x300,0x301,0x302,0x303,0x304,0x306,0x307,0x308,0x30a,0x30b,0x30c)
BELOW = (0x326,0x327,0x328)
GAP_DISPLAY=304
GAP_SMALL=504

def attachments(f,ns,lean):
    # Shorten just the hidden neck. Moving the whole cedilla down also moves
    # its hook and changes its depth relative to the other lower accents.
    name=ns['\u0327']
    g=f['glyf'][name]
    for i in (0,1):
        x,y=g.coordinates[i]
        assert y==264
        g.coordinates[i]=(x-rnd(lean*120),y-120)
    g.recalcBounds(None)
    # The optical size adjustment moves both sidebearings independently.
    # Reuse the actual base translation instead of the entire advance delta.
    for letter,ref in [('ą','á'),('ų','ú')]:
        moves={support_key(v.axes):v.coordinates[1] for v in f['gvar'].variations[ns[ref]]
               if set(v.axes)=={'opsz'}}
        for v in f['gvar'].variations[ns[letter]]:
            if set(v.axes)=={'opsz'} and v.coordinates[1]!=(0,0):
                v.coordinates[1]=moves[support_key(v.axes)]
    for n in f.getGlyphOrder():
        gl=f['glyf'][n]
        if gl.isComposite() and any(c.glyphName==name for c in gl.components):
            gl.recalcBounds(f['glyf'])

def register(f,table,tag,lookups):
    tab=f[table].table
    offset=len(tab.LookupList.Lookup)
    tab.LookupList.Lookup.extend(lookups)
    tab.LookupList.LookupCount+=len(lookups)
    old=list(tab.FeatureList.FeatureRecord)
    feat=ot.FeatureRecord()
    feat.FeatureTag=tag
    feat.Feature=ot.Feature()
    feat.Feature.FeatureParams=None
    feat.Feature.LookupListIndex=list(range(offset,offset+len(lookups)))
    feat.Feature.LookupCount=len(lookups)
    features=sorted(old+[feat],key=lambda r:r.FeatureTag)
    assert len({r.FeatureTag for r in features})==len(features)
    tab.FeatureList.FeatureRecord=features
    tab.FeatureList.FeatureCount=len(features)
    for rec in tab.ScriptList.ScriptRecord:
        for lang in [rec.Script.DefaultLangSys]+[r.LangSys for r in rec.Script.LangSysRecord]:
            if lang is None:continue
            ids=[features.index(old[i]) for i in lang.FeatureIndex]
            lang.FeatureIndex=sorted(ids+[features.index(feat)])
            lang.FeatureCount=len(lang.FeatureIndex)
            if lang.ReqFeatureIndex!=65535:
                lang.ReqFeatureIndex=features.index(old[lang.ReqFeatureIndex])

def narrow_marks(f,ns,lean):
    # The seven existing narrow shapes live inside composites such as î and ĵ.
    # Reuse them for decomposed text as well. Reflect the narrow circumflex
    # in its own slanted coordinate system to make the matching narrow caron.
    base='accent.circumflex.narrow'
    name='accent.caron.narrow'
    g=deepcopy(f['glyf'][base])
    def turn(points):
        h=points[1][1]
        return [(rnd(x+lean*(h-2*y)),h-y) for x,y in reversed(points)]
    g.coordinates=type(g.coordinates)(turn(g.coordinates));g.recalcBounds(None)
    f['glyf'][name]=g
    f.setGlyphOrder(f['glyf'].glyphOrder)
    f['hmtx'][name]=(0,g.xMin)
    f['HVAR'].table.AdvWidthMap.mapping[name]=f['HVAR'].table.AdvWidthMap.mapping[base]
    variations=f['gvar'].variations[name]=deepcopy(f['gvar'].variations[base])
    for v in variations:v.coordinates=turn(v.coordinates[:-4])+v.coordinates[-4:]
    names=['grave','acute','circumflex','tilde','macron','breve','dieresis','caron']
    subs={ns[chr(cp)]:'accent.'+shape+'.narrow' for cp,shape in
          zip((0x300,0x301,0x302,0x303,0x304,0x306,0x308,0x30c),names)}
    f['GDEF'].table.GlyphClassDef.classDefs.update(dict.fromkeys(subs.values(),3))
    return subs

def dotless(f,ns,narrow,above):
    # Filter out lower marks so an intervening cedilla does not hide the
    # top accent. Decompose i-ogonek only when it needs a dotless base.
    tab=f['GSUB'].table.LookupList
    cov=lambda items:otl.buildCoverage(items,f.getReverseGlyphMap())
    def context(action,source,prev=None,following=None):
        idx=len(tab.Lookup)
        tab.Lookup.append(otl.buildLookup([action]));tab.LookupCount+=1
        st=ot.ChainContextSubst();st.Format=3
        st.BacktrackCoverage=[cov(prev)] if prev else []
        st.BacktrackGlyphCount=len(st.BacktrackCoverage)
        st.InputCoverage=[cov(source)];st.InputGlyphCount=1
        st.LookAheadCoverage=[cov(following)] if following else []
        st.LookAheadGlyphCount=len(st.LookAheadCoverage)
        r=ot.SubstLookupRecord();r.SequenceIndex=0;r.LookupListIndex=idx
        st.SubstLookupRecord=[r];st.SubstCount=1
        return otl.buildLookup([st],markFilterSet=0)
    actions={ns['i']:[ns['ı']],ns['j']:[ns['ȷ']],ns['į']:[ns['ı'],ns['\u0328']]}
    soft=context(otl.buildMultipleSubstSubtable(actions),actions,following=above)
    slim=context(otl.buildSingleSubstSubtable(narrow),narrow,prev=[ns[c] for c in 'ıȷIl'])
    # A shaper may normalise ǭ to o + ogonek + macron, or to ō + ogonek.
    # Reuse ō's overhang-aware kern against T in either representation.
    # Filtering skips the intervening lower mark without consuming it.
    pairs={(ns[base],ns[m]):ns[composed] for base,m,composed in
           [('O','̄','Ō'),('o','̄','ō'),('E','̆','Ĕ'),('e','̆','ĕ')]}
    register(f,'GSUB','ccmp',[soft,slim,otl.buildLookup([otl.buildLigatureSubstSubtable(pairs)],markFilterSet=0)])

def mark_pair(f,marks,parents,filter_index):
    # Marks on either side of the baseline form separate attachment chains.
    # Incoming contacts have zero vertical offset for non-spacing top marks.
    # Below, the neck is included when clearing the preceding mark.
    st=ot.MarkMarkPos();st.Format=1;st.ClassCount=1
    glyphs=f.getReverseGlyphMap()
    st.Mark1Coverage=otl.buildCoverage(marks,glyphs)
    st.Mark2Coverage=otl.buildCoverage(parents,glyphs)
    st.Mark1Array=otl.buildMarkArray({n:(0,a) for n,a in marks.items()},glyphs)
    st.Mark2Array=ot.Mark2Array()
    st.Mark2Array.Mark2Record=[otl.buildMark2Record([parents[n]]) for n in st.Mark2Coverage.glyphs]
    st.Mark2Array.Mark2Count=len(parents)
    return otl.buildLookup([st],markFilterSet=filter_index)

def placement(f,ns,lean):
    narrow=narrow_marks(f,ns,lean)
    reverse=f.getReverseGlyphMap()
    sub,=[s for l in f['GPOS'].table.LookupList.Lookup if l.LookupType==4 for s in l.SubTable]
    bases=sub.BaseCoverage.glyphs
    old=dict(zip(bases,sub.BaseArray.BaseRecord))
    incoming=dict(zip(sub.MarkCoverage.glyphs,sub.MarkArray.MarkRecord))
    top={ns[chr(u)] for u in ABOVE}
    below={ns[chr(u)] for u in BELOW}
    assert set(incoming)==top|below
    for src,dst in narrow.items():incoming[dst]=deepcopy(incoming[src])
    top.update(narrow.values())
    sub.MarkCoverage=otl.buildCoverage(incoming,reverse)
    sub.MarkArray.MarkRecord=[incoming[n] for n in sub.MarkCoverage.glyphs]
    sub.MarkArray.MarkCount=len(incoming)
    origin=incoming[ns['\u0301']].MarkAnchor.XCoordinate
    classes={n:r.Class for n,r in incoming.items()}
    special={'accent.sidecaron','accent.turncomma'}
    below_ids={ns['\u0327']:1,ns['\u0328']:2,ns['\u0326']:3}
    assert all(classes[k]==v for k,v in below_ids.items())
    # Preserve a single optical centre for marks on accented and plain bases.
    refs={}
    for n in bases:
        g=f['glyf'][n]
        if not g.isComposite(): continue
        root,m=g.components
        if m.glyphName in special:continue
        c=classes.get(m.glyphName,0)
        refs.setdefault((root.glyphName,c),n)
    refs[ns['ı'],2]=ns['į']
    refs[ns['ȷ'],0]=ns['ĵ']
    # Shoulder angles affect the cut, not the axis of the stem.
    locs=list(product(WEIGHTS,[28],sorted(SIZES,reverse=True)))
    vm=VariationModel([grid(f,l) for l in locs],axisOrder=['wght','opsz'])
    assert vm.mapping[0]==0
    samples=defaultdict(list)
    for w,a,o in locs:
        gs=f.getGlyphSet(location=dict(wght=w,opsz=o,TCUT=a))
        @lru_cache(None)
        def glyph(n):return gs[n]._getGlyphInstance()
        @lru_cache(None)
        def bounds(n):return glyph(n).coordinates.calcBounds()
        def record(key,x,y):
            samples[key].append((rnd(x),rnd(y)))
        gap=GAP_DISPLAY+(GAP_SMALL-GAP_DISPLAY)*(15-o)/7.5
        def offset(x,y):return x-lean*y
        def tilted(x,y):return rnd(x)+rnd(lean*y)
        @lru_cache(None)
        def plain(n):
            l,b,r,t=bounds(n)
            # Centre fallback marks on the current ink, with the italic lean
            # removed. This avoids drift with either weight or optical size.
            xs=[offset(x,y) for x,y in glyph(n).coordinates]
            cx=(max(xs)+min(xs))*.5
            top_y=max(t+448,4624 if t<4500 else 6128)
            # For less common combinations such as Y + ogonek or x + cedilla
            # a fixed fraction of the advance can fall entirely in white space.
            # Take a section across the actual ink, then inset the contact.
            scan=Scan(gs,n)
            def seat(target,dy,neck):
                y=b+dy
                h=y+neck-2
                runs=scan.runs(h)
                if not runs:return (target,y)
                def clamp(run):
                    left,right=run
                    inset=min(225,(right-left)*.50)
                    return max(left+inset,min(right-inset,target+lean*h))-lean*h
                candidates=[clamp(run) for run in runs]
                return min(candidates,key=lambda x:abs(x-target)),y
            result=[(cx,top_y),seat(cx+.04*(max(xs)-min(xs)),184,144),
                    seat(cx+.25*(max(xs)-min(xs)),204,240),(cx,b-448)]
            if n in (ns['O'],ns['o'],ns['Ø'],ns['ø']):
                result[2]=(cx+.174*(max(xs)-min(xs)),200)
            if n in (ns['e'],ns['E'],ns['o'],ns['O']):
                result[1]=(cx,184)
            for cl in range(4):
                ref=refs.get((n,cl))
                if not ref:continue
                m=glyph(ref).components[1]
                y=m.y
                if cl==0:
                    # Canonical height independent of which top mark was used
                    # to find the centre. Actual offsets live on the marks.
                    y=6128 if y>=6000 and y<6400 else 4624 if y<5000 else y
                result[cl]=(m.x-rnd(lean*m.y)+origin,y)
            return result
        for n in bases:
            g=glyph(n)
            if g.isComposite():
                base,m=g.components
                data=list(plain(base.glyphName))
                accent=m.glyphName
                x=m.x-rnd(lean*m.y)+origin
                if accent in below:
                    y=m.y+bounds(accent)[1]-gap
                    # The next mark on the same side clears the whole hook.
                    for mark_name,u in below_ids.items():
                        data[u]=(x,y-bounds(mark_name)[3])
                elif accent=='accent.sidecaron':
                    cx,ty=data[0]
                    data[0]=(cx,max(ty,m.y+bounds(accent)[3]+gap))
                else:
                    data[0]=(x,m.y+bounds(accent)[3]+gap)
            else:data=plain(n)
            for i,(x,y) in enumerate(data):
                record((n,i),tilted(x,y),y)
        for n in sorted(top|below):
            y=bounds(n)[3]+gap if n in top else bounds(n)[1]-gap
            record((n,'next'),tilted(origin,y),y)
    # Store 2D attachment deltas in GDEF alongside the original variable kerns.
    rows={}
    for key,values in samples.items():
        for axis,series in enumerate(zip(*values)):
            deltas=vm.getDeltas(series,round=rnd)
            row={support_key(loc):v for loc,v in zip(vm.supports[1:],deltas[1:]) if v}
            if row:rows[key,axis]=row
    ids=append_rows(f,'GDEF',rows)
    def anchor(key):
        def dev(d):
            return vb.buildVarDevTable(ids[key,d]) if (key,d) in ids else None
        return otl.buildAnchor(*samples[key][0],deviceX=dev(0),deviceY=dev(1))
    for n in bases:
        old[n].BaseAnchor=[anchor((n,c)) for c in range(4)]
    # Only first-level attachment uses the accent's customary optical lift.
    for cp,dy in [(0x304,128),(0x307,96),(0x308,96),(0x30a,-112)]:
        n=ns[chr(cp)]
        incoming[n].MarkAnchor=otl.buildAnchor(origin-rnd(lean*dy),-dy)
        if n in narrow:incoming[narrow[n]].MarkAnchor=deepcopy(incoming[n].MarkAnchor)
    gd=f['GDEF'].table
    assert gd.MarkGlyphSetsDef is None and gd.Version>=0x10002
    gd.MarkGlyphSetsDef=otl.buildMarkGlyphSetsDef([top,below],reverse)
    lookups=[]
    for idx,marks in enumerate((top,below)):
        att={}
        for n in marks:
            y=0 if idx==0 else f['glyf'][n].yMax
            att[n]=otl.buildAnchor(origin+rnd(lean*y),y)
        lookups.append(mark_pair(f,att,{n:anchor((n,'next')) for n in marks},idx))
    register(f,'GPOS','mkmk',lookups)
    dotless(f,ns,narrow,top)

def apply(f):
    f.ensureDecompiled()
    assert f['name'].getDebugName(5)=='Version 1.091'
    ns={chr(cp):n for cp,n in f.getBestCmap().items()}
    lean=tan(radians(-f['post'].italicAngle))
    attachments(f,ns,lean)
    placement(f,ns,lean)
    import protect92
    protect92.apply(f)
    import caps92
    caps92.apply(f)
    f['head'].fontRevision=1.092
    for rec in f['name'].names:
        s=rec.toUnicode()
        if '1.091' in s:rec.string=s.replace('1.091','1.092').encode(rec.getEncoding())

def build(src=Path('Fonts'),dest=Path('Fonts')):
    dest.mkdir(exist_ok=True)
    for p in sorted(src.glob('TynecutGrotesk*-VF.ttf')):
        with TTFont(p) as f:
            apply(f)
            save(f,dest/p.stem)
        print(p.name,'1.092',flush=True)
if __name__=='__main__':build()
