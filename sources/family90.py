"""One Tynecut Grotesk family. Each alternate can be selected independently."""
from pathlib import Path
from collections import defaultdict
from copy import deepcopy
import unicodedata
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.varLib.varStore import VarStoreInstancer
from kern76 import save
from verify79 import require
import kerns85, figures85, joins85, master87, quotes87, weights88

def support_key(s):
    return tuple(sorted((axis,tuple(round(x*16384)/16384 for x in coords)) for axis,coords in s.items()))

def data_row(f,tag,idx):
    store=f[tag].table.VarStore
    data=store.VarData[idx>>16]
    values=defaultdict(int)
    for reg,n in zip(data.VarRegionIndex,data.Item[idx&65535]):
        support=store.VarRegionList.Region[reg].get_support(f['fvar'].axes)
        values[support_key(support)]+=n
    return values

def append_rows(f,tag,rows):
    """Import only the required variation rows. The donor has its own region indices."""
    store=f[tag].table.VarStore
    regions=store.VarRegionList
    axes=f['fvar'].axes
    ids={support_key(r.get_support(axes)):i for i,r in enumerate(regions.Region)}
    keys=sorted({key for row in rows.values() for key,amt in row.items() if amt})
    for k in keys:
        if k not in ids:
            ids[k]=len(regions.Region)
            regions.Region.append(vb.buildVarRegion(dict(k),[a.axisTag for a in axes]))
    regions.RegionCount=len(regions.Region)
    base=len(store.VarData)<<16
    uniq={}
    result={}
    for name,row in rows.items():
        items=tuple(row.get(k,0) for k in keys)
        result[name]=base+uniq.setdefault(items,len(uniq))
    store.VarData.append(vb.buildVarData([ids[k] for k in keys],list(uniq)))
    store.VarDataCount=len(store.VarData)
    return result

def move_anchors(f,name,offset,shifts):
    # Moving a left bearing must preserve the position of a combining
    # mark relative to its base at every weight and optical size.
    index=append_rows(f,'GDEF',{name:shifts})[name]
    for lookup in f['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType!=4:continue
        for sub in lookup.SubTable:
            if name not in sub.BaseCoverage.glyphs:continue
            base=sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index(name)]
            for i,anchor in enumerate(base.BaseAnchor):
                if anchor is None:continue
                require(anchor.Format==1,'unexpected base anchor',name)
                base.BaseAnchor[i]=otl.buildAnchor(anchor.XCoordinate+offset,
                    anchor.YCoordinate,deviceX=vb.buildVarDevTable(index))

def bearings(f):
    advances=f['HVAR'].table.AdvWidthMap.mapping
    rows={}
    right={**master87.BEARINGS, **master87.DISPLAY_RIGHT}
    for cp,name in f.getBestCmap().items():
        c=unicodedata.normalize('NFD',chr(cp))[0]
        if c=='ı':c='i'
        left=master87.DISPLAY_LEFT.get(c,0)
        amount=right.get(c,0)+left
        if not amount or name in rows:continue
        zones=master87.weight_profile if c in 'cy' else master87.display_profile
        glyph=f['glyf'][name]
        n=len(glyph.components if glyph.isComposite() else glyph.coordinates)
        rows[name]=data_row(f,'HVAR',advances[name])
        shifts={}
        for region,sign in zones():
            dx=amount*sign
            if not region:
                width,lsb=f['hmtx'][name]
                f['hmtx'][name]=(width+dx,lsb+left)
                if left:
                    require(not glyph.isComposite(),'unexpected composite',name)
                    glyph.coordinates.translate((left,0))
                    glyph.recalcBounds(f['glyf'])
                continue
            key=support_key(region)
            rows[name][key]+=dx
            if left:shifts[key]=left*sign
            # Keep HVAR and the gvar advance phantom in sync. Only the
            # p moves horizontally. Its right bearing stays constant.
            coords=[(left*sign,0)]*n+[(0,0),(dx,0),(0,0),(0,0)]
            f['gvar'].variations[name].append(TupleVariation(region,coords))
        if left:move_anchors(f,name,left,shifts)
    advances.update(append_rows(f,'HVAR',rows))

def mappings(f):
    g=f['GSUB'].table
    return {r.FeatureTag:g.LookupList.Lookup[r.Feature.LookupListIndex[0]].SubTable[0].mapping
            for r in g.FeatureList.FeatureRecord if r.FeatureTag.startswith('ss') or r.FeatureTag=='tnum'}

def import_shapes(f,b):
    # The base A and H already match. Beam, Keel and Truss already exist
    # in Grotesk, including the accented glyphs and their spacing.
    src=b.getBestCmap()
    require(src==f.getBestCmap(),'donor repertoire mismatch')
    bridge_t={src[ord(c)]:src[ord(c)]+'.bridge' for c in 'TŢŤȚ'}
    nut={src[0x2022]:src[0x2022]+'.nut'}
    extra={**bridge_t,**nut}
    widths={}
    for name,target in extra.items():
        glyph=deepcopy(b['glyf'][name])
        if glyph.isComposite():
            for comp in glyph.components:
                comp.glyphName=extra.get(comp.glyphName,comp.glyphName)
        f['glyf'][target]=glyph
        f['gvar'].variations[target]=deepcopy(b['gvar'].variations[name])
        f['hmtx'][target]=b['hmtx'][name]
        widths[target]=data_row(b,'HVAR',b['HVAR'].table.AdvWidthMap.mapping[name])
        cls=b['GDEF'].table.GlyphClassDef.classDefs.get(name)
        if cls is not None:f['GDEF'].table.GlyphClassDef.classDefs[target]=cls
    f.setGlyphOrder(f['glyf'].glyphOrder)
    f['HVAR'].table.AdvWidthMap.mapping.update(append_rows(f,'HVAR',widths))
    return bridge_t,nut

def import_positioning(f,b,extra):
    """Preserve the actual Bridge T spacing on both sides and its mark anchors."""
    remap=dict(extra)
    for tag,subs in mappings(f).items():
        if tag in ('ss14','ss15','ss16'):
            for src,dst in subs.items():
                remap[src],remap[dst]=dst,src
    pos=f['GPOS'].table
    kern=next(r.Feature for r in pos.FeatureList.FeatureRecord if r.FeatureTag=='kern')
    imports=[]
    variables={}
    for i,lookup in enumerate(b['GPOS'].table.LookupList.Lookup):
        pairs={}
        for j,src in enumerate(lookup.SubTable):
            dst=pos.LookupList.Lookup[i].SubTable[j]
            if lookup.LookupType==4:
                for name,target in extra.items():
                    if name in src.BaseCoverage.glyphs:
                        ix=src.BaseCoverage.glyphs.index(name)
                        record=deepcopy(src.BaseArray.BaseRecord[ix])
                        require(all(not a or a.Format==1 for a in record.BaseAnchor),'variable anchor')
                        dst.BaseCoverage.glyphs.append(target)
                        dst.BaseArray.BaseRecord.append(record)
                dst.BaseArray.BaseCount=len(dst.BaseArray.BaseRecord)
                continue
            require(lookup.LookupType==2 and src.ValueFormat2==0,'unknown kern type')
            if src.Format==2:
                # Identical text classes for both sources. Add Bridge T to
                # the T classes without changing any original membership.
                for name,target in extra.items():
                    if name in dst.Coverage.glyphs:dst.Coverage.glyphs.append(target)
                    for cls in (dst.ClassDef1,dst.ClassDef2):
                        if name in cls.classDefs:cls.classDefs[target]=cls.classDefs[name]
                continue
            for first,row in zip(src.Coverage.glyphs,src.PairSet):
                for pair in row.PairValueRecord:
                    second=pair.SecondGlyph
                    if first not in extra and second not in extra:continue
                    l=remap.get(first,first)
                    r=remap.get(second,second)
                    keys=[(l,r)]
                    if first in extra and second in extra:keys.extend(((first,r),(l,second)))
                    val=deepcopy(pair.Value1)
                    dev=getattr(val,'XAdvDevice',None)
                    if dev:
                        require(dev.DeltaFormat==0x8000,'unknown variation')
                        idx=dev.StartSize<<16|dev.EndSize
                        if idx not in variables:variables[idx]=data_row(b,'GDEF',idx)
                    for key in keys:pairs[key]=(val,None)
        if pairs:imports.append(pairs)
    newids=append_rows(f,'GDEF',variables)
    for pairs in imports:
        seen=set()
        for val,_ in pairs.values():
            if id(val) in seen:continue
            seen.add(id(val))
            dev=getattr(val,'XAdvDevice',None)
            if dev:
                idx=newids[dev.StartSize<<16|dev.EndSize]
                dev.StartSize,dev.EndSize=idx>>16,idx&65535
        kern.LookupListIndex.append(len(pos.LookupList.Lookup))
        pos.LookupList.Lookup.append(otl.buildLookup(otl.buildPairPosGlyphs(pairs,f.getReverseGlyphMap())))
    kern.LookupCount=len(kern.LookupListIndex)
    pos.LookupList.LookupCount=len(pos.LookupList.Lookup)

def features(f,bridge_t,nut):
    g=f['GSUB'].table
    items={r.FeatureTag:r for r in g.FeatureList.FeatureRecord}
    old=list(items)
    def add(tag,subs,label=None):
        rec=ot.FeatureRecord()
        rec.FeatureTag=tag
        feat=rec.Feature=ot.Feature()
        feat.FeatureParams=None
        if label:
            param=feat.FeatureParams=ot.FeatureParamsStylisticSet()
            param.Version=0
            param.UINameID=f['name'].addName(label,platforms=((3,1,0x409),))
        feat.LookupListIndex=[len(g.LookupList.Lookup)]
        feat.LookupCount=1
        g.LookupList.Lookup.append(otl.buildLookup([otl.buildSingleSubstSubtable(subs)]))
        items[tag]=rec
    maps=mappings(f)
    individual={**maps['ss14'],**maps['ss15'],**maps['ss16'],**bridge_t,**nut}
    add('ss17',bridge_t,'Bridge')
    add('ss18',nut,'Nut')
    # Publish the whole alternate inventory for manual glyph pickers.
    # A single substitution suffices as each base has exactly one alternate.
    add('aalt',{**individual,**maps['ss07'],**maps['ss19']})
    # The encoded digits are already proportional. An explicit pnum
    # selection can restore them if a layout also requests tnum.
    add('pnum',{v:k for k,v in maps['tnum'].items()})
    tags=sorted(items)
    for record in g.ScriptList.ScriptRecord:
        script=record.Script
        for lang in [script.DefaultLangSys]+[r.LangSys for r in script.LangSysRecord]:
            if not lang:continue
            active={old[i] for i in lang.FeatureIndex}.union(set(tags)-set(old))
            if lang.ReqFeatureIndex!=65535:lang.ReqFeatureIndex=tags.index(old[lang.ReqFeatureIndex])
            lang.FeatureIndex=[i for i,t in enumerate(tags) if t in active]
            lang.FeatureCount=len(lang.FeatureIndex)
    g.FeatureList.FeatureRecord=[items[k] for k in tags]
    g.FeatureList.FeatureCount=len(items)
    g.LookupList.LookupCount=len(g.LookupList.Lookup)

def combine(f,b):
    require(f['name'].getDebugName(5)==b['name'].getDebugName(5)=='Version 1.084','require Study 84')
    f.ensureDecompiled()
    b.ensureDecompiled()
    bearings(f)
    kerns85.apply(f)
    figures85.apply(f)
    joins85.apply(f)
    import legibility85
    legibility85.apply(f)
    bridge_t,nut=import_shapes(f,b)
    import_positioning(f,b,{**bridge_t,**nut})
    features(f,bridge_t,nut)
    master87.apply(f)
    quotes87.apply(f)
    weights88.apply(f)
    import core90, letters90, punct90, math90, editorial90, symbols90, position90, terminal90, shoulder90
    terminal90.apply(f)
    shoulder90.apply(f)
    core90.build(f,(letters90,punct90,math90,editorial90,symbols90),append_rows)
    position90.apply(f)
    f['head'].fontRevision=1.090
    for rec in f['name'].names:
        value=rec.toUnicode().replace('1.084','1.090').replace('Tynecut Grotesk VF','Tynecut Grotesk').replace('TynecutGroteskVF','TynecutGrotesk')
        rec.string=value.encode(rec.getEncoding())

def build(src=Path('stages'),dest=Path('Fonts')):
    dest.mkdir(exist_ok=True)
    for style in ('','-Italic'):
        stem='TynecutGrotesk'+style+'-VF'
        with TTFont(src/(stem+'.ttf')) as f,TTFont(src/('TynecutBridge'+style+'-VF.ttf')) as b:
            combine(f,b)
            save(f,dest/stem)
        print('Built',stem,flush=True)

if __name__=='__main__':build()
