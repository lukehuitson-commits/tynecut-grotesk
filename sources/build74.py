"""Tynecut Study 74. Add a text-size variation to the approved display fonts.
Run with Python 3, fontTools and Brotli. Original display sources are in source/.
"""
import sys,copy,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('source').resolve()))
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.models import VariationModel,normalizeLocation
from fontTools.varLib import builder
from fontTools.otlLib.builder import buildStatTable
from fontTools.misc.roundTools import otRound
import Tynecut, families,lowerstroke,upperstroke,figurestroke,symbols59,bearings59

ROOT=Path('Fonts')
ROOT.mkdir(exist_ok=True)
PROOF=Path('preview-faces')
PROOF.mkdir(exist_ok=True)
W=[400,300,700,900]
ANGLES=(*range(0,25,3),26,28)
GRID=[(w,a) for w in W for a in ANGLES]
AXES={'wght':(300,400,900),'TCUT':(0,28,28)}
KEYS=list(AXES)+['opsz']
MODELS=VariationModel([normalizeLocation(dict(wght=w,TCUT=a),AXES) for w,a in GRID],axisOrder=list(AXES))
PX=tuple(q[0] for q in bearings59.KNOTS)
# opsz uses typographic points. 7.5pt at 96 pixels/inch corresponds to 10px.
knots=[(px-20)/10 for px in PX]
spregions=[dict(opsz=(knots[max(i-1,0)],k,knots[i+1])) for i,k in enumerate(knots[:-1])]
# The reserved .notdef follows the base X, which is shared in the source.
identifiers={Tynecut.name(c):c for c in Tynecut.D}
identifiers.update({'.notdef':'.notdef','space':'space'})

def calc_drawing_deltas(edition):
    all_deltas={k:[] for k in identifiers}
    earlier={Tynecut.name(c):[] for c in 'kvwxz'}
    for w,a in GRID:
        src=Tynecut.master(w,a,edition)
        for name,c in identifiers.items():
            if name in ('space','.notdef'):continue
            glyph=src['glyf'][name]
            original=glyph.coordinates.copy()
            if c[0].isupper(): module=upperstroke
            elif c[0].islower(): module=lowerstroke
            elif c[0].isdigit(): module=figurestroke
            else: module=symbols59
            module.adjust(c,glyph,w,a,edition)
            if name in earlier:
                earlier[name].append(glyph.coordinates-original)
                if c=='k':
                    # The existing optical change already lightens the
                    # diagonals at small sizes. Blend the new join into it.
                    Tynecut.ease_k(glyph,w,scale=-{300:0,400:.65,700:.3,900:.3}[w])
                else:
                    lowerstroke.diagonals(c,glyph,w)
            if len(glyph.coordinates)!=len(original):raise ValueError(c)
            all_deltas[name].append(glyph.coordinates-original)
    all_deltas['.notdef']=[g.copy() for g in all_deltas[Tynecut.name('X')]]
    return variations(all_deltas), variations(earlier)

def variations(all_deltas):
    out={}
    for name,changes in all_deltas.items():
        if not changes:continue
        # Round deltas at each step of the model just as varLib does.
        for support,delta in zip(MODELS.supports,MODELS.getDeltas(changes,round=lambda c:GlyphCoordinates([(otRound(x),otRound(y)) for x,y in c]))):
            if not any(x or y for x,y in delta):continue
            supp={**support,'opsz':(-1,-1,0)}
            out.setdefault(name,[]).append(TupleVariation(supp,list(delta)+[(0,0)]*4))
    return out

def add_axis(f):
    axis=Axis()
    axis.axisTag='opsz'
    axis.minValue=7.5
    axis.defaultValue=axis.maxValue=15
    axis.axisNameID=f['name'].addName('Optical size')
    for instance in f['fvar'].instances:
        instance.coordinates['opsz']=15
    f['fvar'].axes.append(axis)
    for table in ('HVAR','GDEF'):
        regions=f[table].table.VarStore.VarRegionList
        assert regions.RegionAxisCount==2
        for reg in regions.Region:
            reg.VarRegionAxis.append(builder.buildVarRegionAxis((0,0,0)))
        regions.RegionAxisCount=3
    buildStatTable(f,[
      dict(tag='wght',name='Weight',values=[dict(value=w,name=n,flags=2 if w==400 else 0) for w,(n,_) in Tynecut.styles.items()]),
      dict(tag='TCUT',name='Mitre',values=[dict(value=0,name='Straight'),dict(value=28,name='Tyne 1928',flags=2)]),
      dict(tag='opsz',name='Optical size',values=[dict(value=7.5,name='Small text'),dict(value=10.5,name='Text'),dict(value=15,name='Display',flags=2)])])
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.054','1.074').encode(rec.getEncoding())
    f['head'].fontRevision=1.074

def add_spacing(f,edition,rounds=True):
    # Keep the original width regions. Rebuild their shared index mapping
    # because two equally wide glyphs may now have different sidebearings.
    h=f['HVAR'].table
    old=h.VarStore
    assert h.LsbMap is None and h.RsbMap is None
    regions=old.VarRegionList
    base=regions.RegionCount
    for r in spregions:regions.Region.append(builder.buildVarRegion(r,KEYS))
    regions.RegionCount=len(regions.Region)
    items=[];indexes=[];lookup={}
    for i,name in enumerate(f.getGlyphOrder()):
        idx=h.AdvWidthMap.mapping[name] if h.AdvWidthMap else i
        data=old.VarData[idx>>16]
        values=[0]*base
        for n,val in zip(data.VarRegionIndex,data.Item[idx&65535]):values[n]=val
        l,r=bearings59.extra(identifiers[name],edition)
        glyph=f['glyf'][name]
        length=len(glyph.coordinates) if glyph.numberOfContours else 0
        dl,dr=Tynecut.round_sides.get(identifiers[name],(0,0)) if rounds else (0,0)
        for support,(px,strength) in zip(spregions,bearings59.KNOTS):
            refund=bearings59.RETURN[px]
            left=round(8*(l*strength+dl*refund))
            advance=left+round(8*(r*strength+dr*refund))
            values.append(advance)
            # Shift the ink by the left bearing. Keep origin phantom at zero,
            # advance phantom and HVAR agree across all rendering engines.
            pts=[(left,0)]*length+[(0,0),(advance,0),(0,0),(0,0)]
            f['gvar'].variations[name].append(TupleVariation(support,pts))
        key=tuple(values)
        if key not in lookup:
            lookup[key]=len(items);items.append(values)
        indexes.append(lookup[key])
    h.VarStore=builder.buildVarStore(regions,[builder.buildVarData(range(regions.RegionCount),items)])
    h.AdvWidthMap=builder.buildVarIdxMap(indexes,f.getGlyphOrder())

def match_rounds(f,edition,text_spacing):
    """Keep OP as the reference at every weight and optical size.

    Only add pairs that have no pre-existing kerning. Leave the underlying
    sidebearings intact, e.g. the protective space ahead of C after t.
    """
    from fontTools.otlLib import builder as otl
    from spacing import round_stem_pairs
    store=f['GDEF'].table.VarStore
    regions=store.VarRegionList
    # Normalised weight of Bold on the 400–900 part of the axis.
    mid=(700-400)/(900-400)
    supports=[{'wght':(0,mid,1)},{'wght':(mid,1,1)},*spregions]
    lookup,=f['GPOS'].table.LookupList.Lookup
    assert lookup.LookupType==2 and all(st.Format==1 for st in lookup.SubTable)
    existing={(first,rec.SecondGlyph) for st in lookup.SubTable
              for first,ps in zip(st.Coverage.glyphs,st.PairSet)
              for rec in ps.PairValueRecord}
    values={}
    records={}
    def extra(a,b):
        return bearings59.extra(a,edition)[1]+bearings59.extra(b,edition)[0]
    for (a,b),(base,margin) in round_stem_pairs(edition).items():
        # These sides all receive the same optical refund as O and P.
        # The extra text-size space differs for M, N, H, I and D.
        difference=extra('O','P')-extra(a,b) if text_spacing else 0
        deltas=(-48 if margin else 0,-88 if margin else 0,
                *(round(8*difference*strength) for px,strength in bearings59.KNOTS[:-1]))
        value=dict(XAdvance=base*8)
        if any(deltas):
            idx=values.setdefault(deltas,len(values))
            value['XAdvDevice']=builder.buildVarDevTable((len(store.VarData)<<16)|idx)
        elif not base:
            continue
        pair=(Tynecut.name(a),Tynecut.name(b))
        assert pair not in existing
        records[pair]=(otl.buildValue(value),None)
    # Reuse existing weight regions wherever possible.
    region_ids=[]
    for support in supports:
        reg=builder.buildVarRegion(support,KEYS)
        if reg not in regions.Region:regions.Region.append(reg)
        region_ids.append(regions.Region.index(reg))
    regions.RegionCount=len(regions.Region)
    store.VarData.append(builder.buildVarData(region_ids,list(values)))
    store.VarDataCount=len(store.VarData)
    lookup.SubTable.extend(otl.buildPairPosGlyphs(records,f.getReverseGlyphMap()))
    lookup.SubTableCount=len(lookup.SubTable)

def make(edition):
    prefix=families.editions[edition].replace(' ','')+'-VF'
    src=Path('source',prefix+'.ttf')
    outlines,earlier=calc_drawing_deltas(edition)
    previous={name:v for name,v in outlines.items() if name not in {Tynecut.name(c) for c in 'vwxz'}}
    old_k={**outlines,Tynecut.name('k'):earlier.pop(Tynecut.name('k'))}
    previous.update(earlier)
    print(edition,len(outlines),'with stroke changes',flush=True)
    for mode in ('both','spacing','stroke','prior','previous','wider','earlier','upright','byker','lover','caps','edges','diagonals','shortlist','stems'):
        f=TTFont(src.with_name(prefix+'-'+mode+'.ttf') if mode in ('prior','wider','earlier','upright','byker','lover','caps','diagonals','shortlist','stems') else src)
        # Decompile all axis-sensitive tables with the old axis list first.
        f.ensureDecompiled()
        add_axis(f)
        if mode!='edges':match_rounds(f,edition,mode!='stroke')
        if mode!='spacing':
            comparison={'prior':old_k,'previous':previous}.get(mode,outlines)
            for name,variations in comparison.items():
                for t in variations:
                    assert len(t.coordinates)==len(f['glyf'][name].coordinates)+4,name
                f['gvar'].variations[name].extend(copy.deepcopy(variations))
        if mode!='stroke':add_spacing(f,edition,rounds=mode!='wider')
        # Unify the source and optical masters on the binary F2Dot14 grid
        # before resampling the digits and positioning composite accents.
        from io import BytesIO
        buf=BytesIO()
        f.save(buf)
        buf.seek(0)
        f=TTFont(buf)
        import latin67
        latin67.extend(f)
        import eye69
        eye69.apply(f)
        base=(ROOT/prefix) if mode=='both' else (PROOF/(prefix+'-'+mode))
        if mode=='both':f.save(str(base)+'.ttf')
        f.flavor='woff2'
        f.save(str(base)+'.woff2')
        print(base,flush=True)
if __name__=='__main__':
    for edition in families.editions:make(edition)
