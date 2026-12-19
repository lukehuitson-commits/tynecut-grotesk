"""Study 79. Add optional equal-width figures while leaving the default
Unicode digits and the existing spacing and substitutions intact."""
from pathlib import Path
from copy import deepcopy
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.misc.roundTools import otRound
from kern76 import save

def feature(font,subs):
    table=font['GSUB'].table
    features=table.FeatureList
    lookups=table.LookupList
    assert features.FeatureRecord[-1].FeatureTag<'tnum'
    rec=ot.FeatureRecord()
    rec.FeatureTag='tnum'
    rec.Feature=ot.Feature()
    rec.Feature.FeatureParams=None
    rec.Feature.LookupCount=1
    rec.Feature.LookupListIndex=[len(lookups.Lookup)]
    lookups.Lookup.append(buildLookup([buildSingleSubstSubtable(subs)]))
    lookups.LookupCount=len(lookups.Lookup)
    # The existing superior lookup comes first. A raised figure stays
    # raised in an application which enables both features.
    for record in table.ScriptList.ScriptRecord:
        script=record.Script
        for lang in [script.DefaultLangSys]+[x.LangSys for x in script.LangSysRecord]:
            if lang:
                lang.FeatureIndex.append(len(features.FeatureRecord))
                lang.FeatureCount=len(lang.FeatureIndex)
    features.FeatureRecord.append(rec)
    features.FeatureCount=len(features.FeatureRecord)

def advance(t):
    assert t.coordinates[-4] in (None,(0,0))
    return (t.coordinates[-3] or (0,0))[0]

def extend(f):
    f.ensureDecompiled()
    assert f['name'].getDebugName(5)=='Version 1.078'
    cmap=f.getBestCmap()
    digits=[cmap[c] for c in range(48,58)]
    widths=f['hmtx'].metrics
    hvar=f['HVAR'].table
    assert hvar.LsbMap is None and hvar.RsbMap is None
    idx=hvar.AdvWidthMap.mapping
    glyphs=f['glyf']
    gvar=f['gvar'].variations
    # Follow the four, which gains the most width at heavier weights.
    # The extra 1/1000 em exactly matches zero in Regular and Light.
    four=digits[4]
    cell=widths[four][0]+8
    subst={}
    italic=bool(f['head'].macStyle & 2)
    for d,src in enumerate(digits):
        dst=src+'.tnum'
        assert dst not in glyphs
        subst[src]=dst
        outline=deepcopy(glyphs[src])
        assert not outline.isComposite()
        # Keep the existing optical bearings. A narrow one needs its
        # stem pulled back slightly to compensate for the flag.
        shift=otRound((cell-widths[src][0])/2)
        if d==1:shift-=8*(51 if italic else 44)
        outline.coordinates.translate((shift,0))
        outline.recalcBounds(glyphs)
        glyphs[dst]=outline
        widths[dst]=(cell,outline.xMin)
        idx[dst]=idx[four]
        # Retain the exact contours and translate all ink by half the
        # difference in advances at every variation support. The fourth
        # digit also supplies the matching gvar advance phantom.
        variations=deepcopy(gvar[src])
        residual={}
        for n,factor in [(four,1),(src,-1)]:
            for var in gvar[n]:
                if advance(var):
                    key=tuple(sorted(var.axes.items()))
                    residual[key]=residual.get(key,0)+factor*advance(var)
        for key,dx in residual.items():
            if not dx:continue
            variations.append(TupleVariation(dict(key),[(otRound(dx/2),0)]*len(outline.coordinates)+[(0,0),(dx,0),(0,0),(0,0)]))
        gvar[dst]=variations
    f.setGlyphOrder(glyphs.glyphOrder)
    # The beam I reaches past its stem. Preserve the existing variable
    # allowance for 4 followed by I or its accents. Never kern columns
    # of digits, currency signs or separators against a tabular number.
    copied=0
    for lookup in f['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType!=2: continue
        for sub in lookup.SubTable:
            if sub.Format!=1 or four not in sub.Coverage.glyphs: continue
            pairs=deepcopy(sub.PairSet[sub.Coverage.glyphs.index(four)])
            pairs.PairValueRecord=[p for p in pairs.PairValueRecord
                if p.SecondGlyph not in digits and p.SecondGlyph!=cmap[ord('%')]]
            pairs.PairValueCount=len(pairs.PairValueRecord)
            if not pairs.PairValueCount:continue
            copied+=pairs.PairValueCount
            sub.Coverage.glyphs.append(subst[four])
            sub.PairSet.append(pairs)
            sub.PairSetCount=len(sub.PairSet)
    assert copied==10
    feature(f,subst)
    f['head'].fontRevision=1.079
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.078','1.079').encode(rec.getEncoding())
    print(f['name'].getDebugName(4),len(subst),'tabular digits',len(f.getGlyphOrder()),'glyphs')
def build(src=Path('Fonts'),dest=Path('Fonts')):
    for path in sorted(src.glob('Tynecut*-VF.ttf')):
        f=TTFont(path)
        extend(f)
        save(f,dest/path.stem)
if __name__=='__main__':build()
