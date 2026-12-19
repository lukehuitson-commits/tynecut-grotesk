"""Compose additional Latin letters with the existing variable mark anchors.

Run apply(font) at 8,000 units before grid95. Run python3 marks96.py Fonts
on the exported TTFs and WOFF2s to check outlines, spacing and normalisation.
"""
from collections import defaultdict
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from family90 import append_rows, data_row, support_key

LETTERS='ǾǿẼẽǓǔǍǎȞȟǨǩǦǧ'

def _anchor(f,a,axis):
    dev=getattr(a,axis+'DeviceTable',None)
    row=defaultdict(int)
    if dev is not None:
        assert dev.DeltaFormat==0x8000
        row.update(data_row(f,'GDEF',(dev.StartSize<<16)+dev.EndSize))
    return getattr(a,axis+'Coordinate'),row

def _kern(f,aliases,components):
    # The new glyphs come last. Explicit pairs and class-based lookups need
    # the base glyph's membership both before and after the neighbour.
    rank=f.getReverseGlyphMap()
    ordered=sorted(aliases,key=rank.get)
    for lk in f['GPOS'].table.LookupList.Lookup:
        if lk.LookupType==8:
            # Preserve existing contextual clearance for Tǎ, Tǔ and T/Yẽ.
            # The plain unaccented T + lowercase filter is deliberately
            # left alone. Its tighter spacing would interfere with the mark.
            extra=[]
            for st in lk.SubTable:
                if st.Format!=3 or st.LookAheadGlyphCount!=2:continue
                a,b=st.LookAheadCoverage
                matches=[n for n in ordered if components[n][0] in a.glyphs
                         and components[n][1] in b.glyphs]
                if matches:
                    copy=deepcopy(st)
                    copy.LookAheadCoverage=[otl.buildCoverage(matches,rank)]
                    copy.LookAheadGlyphCount=1
                    extra.append(copy)
            if extra:
                lk.SubTable.extend(extra)
                lk.SubTableCount=len(lk.SubTable)
        if lk.LookupType not in (1,2):continue
        for st in lk.SubTable:
            cov=st.Coverage.glyphs
            ids={n:i for i,n in enumerate(cov)}
            new=[n for n in ordered if aliases[n] in ids]
            if lk.LookupType==2 and st.Format==1:
                for group in st.PairSet:
                    seconds={c.SecondGlyph:c for c in group.PairValueRecord}
                    for n in ordered:
                        if aliases[n] in seconds and n not in seconds:
                            rec=deepcopy(seconds[aliases[n]])
                            rec.SecondGlyph=n
                            group.PairValueRecord.append(rec)
                    group.PairValueCount=len(group.PairValueRecord)
                st.PairSet.extend(st.PairSet[ids[aliases[n]]] for n in new)
                st.PairSetCount=len(st.PairSet)
            elif lk.LookupType==2:
                assert st.Format==2
                for cls in [st.ClassDef1,st.ClassDef2]:
                    d=cls.classDefs
                    d.update({n:d[b] for n,b in aliases.items() if b in d})
            elif st.Format==2:
                st.Value.extend(st.Value[ids[aliases[n]]] for n in new)
                st.ValueCount=len(st.Value)
            else:assert st.Format==1
            cov.extend(new)

def apply(f):
    assert f['head'].unitsPerEm==8000
    f.ensureDecompiled()
    cmap=f.getBestCmap()
    assert not any(ord(c) in cmap for c in LETTERS)
    names={chr(cp):n for cp,n in cmap.items()}
    subs=[s.mapping for lk in f['GSUB'].table.LookupList.Lookup
          if lk.LookupType==1 for s in lk.SubTable]
    lookups=f['GPOS'].table.LookupList.Lookup
    st,=[s for lk in lookups if lk.LookupType==4 for s in lk.SubTable
          if names['Ø'] in s.BaseCoverage.glyphs]
    mark=dict(zip(st.MarkCoverage.glyphs,st.MarkArray.MarkRecord))
    bases=dict(zip(st.BaseCoverage.glyphs,st.BaseArray.BaseRecord))
    tops={n:r.Mark2Anchor[0] for lk in lookups if lk.LookupType==6
          for s in lk.SubTable for n,r in zip(s.Mark2Coverage.glyphs,s.Mark2Array.Mark2Record)}
    components={}
    for c in LETTERS:
        b,m=normalize('NFD',c)
        n='uni%04X'%ord(c)
        components[n]=(names[b],names[m])
        for sub in subs:
            if names[b] in sub:
                sub[n]=n+'.alt'
                components[n+'.alt']=(sub[names[b]],names[m])
        for table in f['cmap'].tables:
            if table.isUnicode(): table.cmap[ord(c)]=n
    aliases={}
    rows={}
    gm=f['glyf']
    for n,(b,m) in components.items():
        aliases[n]=b
        assert mark[m].Class==0 and mark[m].MarkAnchor.Format==1
        rec=deepcopy(bases[b])
        g=deepcopy(gm[names['Ó']])
        base,accent=g.components
        base.glyphName=b
        accent.glyphName=m
        # Resolve the exact variable mark origin including italic slant.
        # Reusing the mark-to-mark position also keeps subsequent accents
        # on the original sheared axis above the new precomposed letter.
        post=[]
        offsets=defaultdict(lambda:[(0,0)]*6)
        for i,axis in enumerate('XY'):
            val,delta=_anchor(f,rec.BaseAnchor[0],axis)
            start=val-getattr(mark[m].MarkAnchor,axis+'Coordinate')
            setattr(accent,axis.lower(),start)
            jump,extra=_anchor(f,tops[m],axis)
            post.append(start+jump)
            rows[n,i]={k:delta[k]+extra[k] for k in delta.keys()|extra.keys()}
            for k,change in delta.items():
                if change:
                    vec=list(offsets[k][1]);vec[i]=change;offsets[k][1]=tuple(vec)
        rec.BaseAnchor[0]=otl.buildAnchor(*post)
        for v in f['gvar'].variations[b]:
            if any(pt!=(0,0) for pt in v.coordinates[-4:]):
                key=support_key(v.axes)
                for i,(x,y) in enumerate(v.coordinates[-4:]):
                    u,t=offsets[key][i+2];offsets[key][i+2]=(x+u,y+t)
        gm[n]=g
        g.recalcBounds(gm)
        f['hmtx'][n]=(f['hmtx'][b][0],g.xMin)
        f['gvar'].variations[n]=[TupleVariation(dict(key),offsets[key]) for key in sorted(offsets)]
        widths=f['HVAR'].table.AdvWidthMap.mapping
        widths[n]=widths[b]
        f['GDEF'].table.GlyphClassDef.classDefs[n]=1
        bases[n]=rec
        st.BaseCoverage.glyphs.append(n)
        st.BaseArray.BaseRecord.append(rec)
    st.BaseArray.BaseCount=len(st.BaseCoverage.glyphs)
    f.setGlyphOrder(gm.glyphOrder)
    ids=append_rows(f,'GDEF',rows)
    for n in components:
        a=bases[n].BaseAnchor[0]
        bases[n].BaseAnchor[0]=otl.buildAnchor(a.XCoordinate,a.YCoordinate,
              deviceX=vb.buildVarDevTable(ids[n,0]),deviceY=vb.buildVarDevTable(ids[n,1]))
    _kern(f,aliases,components)
    f['OS/2'].recalcUnicodeRanges(f)
    f['OS/2'].recalcAvgCharWidth(f)

def verify(path):
    from stack92 import shape
    from fontTools.varLib.varStore import VarStoreInstancer
    from fontTools.misc.fixedTools import floatToFixedToFloat
    from shoulder90 import SIZES

    with TTFont(path,recalcTimestamp=False) as f, TemporaryDirectory() as tmp:
        names={chr(cp):n for cp,n in f.getBestCmap().items()}
        actual=path
        if f.flavor:
            actual=Path(tmp)/'proof.ttf'
            f.flavor=None
            f.save(actual)
        features='ss07,ss15,ss17,ss19,cpsp'
        targets={}
        for c in LETTERS:
            b,m=normalize('NFD',c)
            targets[names[c]]=(names[b],names[m])
            if c in 'ǍȞǨ':
                alt=f['glyf'][names[c]+'.alt'].components[0].glyphName
                assert alt!=names[b]
                targets[names[c]+'.alt']=(alt,names[m])
        lookups=f['GPOS'].table.LookupList.Lookup
        markbase,=[s for lk in lookups if lk.LookupType==4 for s in lk.SubTable
                   if names['Ø'] in s.BaseCoverage.glyphs]
        anchors=dict(zip(markbase.BaseCoverage.glyphs,markbase.BaseArray.BaseRecord))
        marks=dict(zip(markbase.MarkCoverage.glyphs,markbase.MarkArray.MarkRecord))
        checks=compares=0
        min_gap=float('inf')
        max_drift=max_top=0
        cuts=next(a for a in f['fvar'].axes if a.axisTag in ('TCUT','SHRP'))
        scale=f['head'].unitsPerEm/2000
        forms=['T'+c+'Y' for c in LETTERS]+['Y'+c+'T' for c in LETTERS]
        forms+=['A'+c+'K' for c in 'ØøǾǿ']+['T'+c+'T' for c in 'ØøǾǿ']
        forms+=['A'+c+'\u0304' for c in LETTERS]
        lines=sorted(set(forms)|{normalize('NFD',s) for s in forms})
        for w,o,t in product(range(300,901,100),list(SIZES)+[16],
                              (cuts.minValue,cuts.maxValue/2,cuts.maxValue)):
            loc={'wght':w,'opsz':o,cuts.axisTag:t}
            gs=f.getGlyphSet(location=loc)
            normalized={tag:floatToFixedToFloat(v,14) for tag,v in f.normalizeLocation(loc).items()}
            var=VarStoreInstancer(f['GDEF'].table.VarStore,f['fvar'].axes,normalized)
            for n,(base,mark) in targets.items():
                glyph=gs[n]._getGlyphInstance()
                b,a=glyph.components
                assert (b.glyphName,a.glyphName,b.x,b.y)==(base,mark,0,0),(n,loc)
                assert abs(gs[n].width-gs[base].width)<scale,(path,n,loc)
                parent=gs[base]._getGlyphInstance().coordinates.calcBounds()
                accent=gs[mark]._getGlyphInstance().coordinates.calcBounds()
                gap=accent[1]+a.y-parent[3]
                hi=accent[3]+a.y
                assert gap>0 and hi<=f['OS/2'].usWinAscent,(path,n,loc,gap,hi)
                min_gap=min(min_gap,gap)
                max_top=max(max_top,hi)
                anchor=anchors[base].BaseAnchor[0]
                for ax,offset in (('X',a.x),('Y',a.y)):
                    expected=getattr(anchor,ax+'Coordinate')-getattr(marks[mark].MarkAnchor,ax+'Coordinate')
                    dev=getattr(anchor,ax+'DeviceTable',None)
                    if dev:expected+=var[(dev.StartSize<<16)+dev.EndSize]
                    max_drift=max(max_drift,abs(offset-expected))
                    assert abs(offset-expected)<=1.55*scale,(path,n,loc,ax,offset,expected)
                checks+=1
            spec=','.join(k+'='+str(v) for k,v in loc.items())
            for feat in ('',features):
                runs=shape(actual,lines,spec,feat)
                for line in forms:
                    assert runs[line]==runs[normalize('NFD',line)],(path,line,loc,feat)
                    compares+=1
                for letter in LETTERS:
                    record=runs['T'+letter+'Y'][1]
                    suffix='.alt' if feat and letter in 'ǍȞǨ' else ''
                    assert record['g']==names[letter]+suffix,(letter,record,loc)
                for b,c in [('Ø','Ǿ'),('ø','ǿ')]:
                    for context in ['A{}K','T{}T']:
                        def spacing(letter):
                            return [(g['ax'],g['dx'],g['dy']) for g in runs[context.format(letter)]]
                        assert spacing(c)==spacing(b),(path,context,c,loc,feat)
        print(path.name,checks,'composites,',compares,'NFC/NFD checks,',
              'min clearance %.2f, peak anchor drift %.3f, highest accent %.2f of %d units'%
              (min_gap,max_drift,max_top,f['OS/2'].usWinAscent),flush=True)

if __name__=='__main__':
    from argparse import ArgumentParser
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('folder',nargs='?',type=Path,default=Path('Fonts'))
    root=ap.parse_args().folder
    paths=sorted(p for p in root.glob('TynecutGrotesk*') if p.suffix in ('.ttf','.woff2'))
    assert paths,'No input fonts'
    for p in paths: verify(p)
