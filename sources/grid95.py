"""Tynecut Grotesk, Study 95. Export the 8k masters on a 2k production grid."""
from itertools import product
from functools import lru_cache
from pathlib import Path
import shutil
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.models import supportScalar
from fontTools.varLib.varStore import OnlineVarStoreBuilder
from kern76 import save
from fitcomb95 import fit
from terminal90 import CORNERS

TAGS=('wght','TCUT','opsz')
SCALE=4
def key(axes):
    return tuple(tuple(axes.get(tag,(0.,0.,0.))) for tag in TAGS)

def knots(keys):
    # All source peaks and intermediate breakpoints are explicit. Interpolation
    # in each resulting cell is multilinear. Evaluate the full sum before
    # rounding, including overlapping deltas contributed by later drawing passes.
    return tuple(tuple(sorted({0.}|{x for k in keys for x in k[j]})) for j in range(3))

@lru_cache(72)
def matrix(keys,axes):
    ar=np.ones((1,1,1,len(keys)))
    for j,grid in enumerate(axes):
        factors=np.array([[supportScalar({'x':x},{'x':k[j]}) for k in keys]for x in grid])
        ar=ar*factors.reshape([len(grid) if d==j else 1 for d in range(3)]+[len(keys)])
    return ar.reshape(-1,len(keys))

def field(base,keys,deltas,axes):
    # Summation order is fixed so ties at half-units are reproducible.
    if keys:
        base=base+np.einsum('ik,kj->ij',matrix(keys,axes),deltas)
    return np.asarray(base,dtype=float).reshape([*map(len,axes),-1])/SCALE

def quantize(values):
    return np.floor(np.round(values,8)+.5).astype(np.int32)

@lru_cache(None)
def tents(axes):
    result=[]
    for ns in axes:
        result.append([((ns[j-1] if j else x),x,(ns[j+1] if j+1<len(ns) else x)) if x else None
                       for j,x in enumerate(ns)])
    return [dict((tag,v) for tag,v in zip(TAGS,t) if v) for t in product(*result)]

def encode(axes,values):
    # Separable finite differences relative to the default on each axis.
    # Every vertex reproduces the fitted master exactly, including combinations
    # of optical size, weight and cut. Omit unneeded all-zero terms.
    shape=values.shape
    center=tuple(a.index(0) for a in axes)
    base=values[center].copy()
    d=values.copy()
    for j,z in enumerate(center):
        m=np.moveaxis(d,j,0)
        m[:z]-=m[z]
        m[z+1:]-=m[z]
    d[center]=0
    rows=d.reshape(-1,shape[-1])
    supports=tents(axes)
    return base,[(supports[i],rows[i]) for i in np.flatnonzero(rows.any(1))]

@lru_cache(None)
def split_axis(nodes):
    """Coarse supports first, followed by the interior design breakpoints."""
    order=[(nodes.index(0),None)]
    for s in (-1,1):
        side=[i for i,x in enumerate(nodes) if x*s>0]
        if not side:continue
        far=side[0] if s<0 else side[-1]
        peak=nodes[far]
        low=min(0,peak)
        high=max(0,peak)
        order.append((far,(low,peak,high)))
        def branch(a,b):
            interior=[i for i in side if a<nodes[i]<b]
            if not interior:return
            j=min(interior,key=lambda i:abs(nodes[i]-(a+b)/2))
            m=nodes[j]
            order.append((j,(a,m,b)))
            branch(a,m)
            branch(m,b)
        branch(low,high)
    return order

@lru_cache(None)
def layers(axes):
    """Store the broad cut first. Subdivide only where a correction is needed."""
    weights,angles,sizes=axes
    q=split_axis(angles)
    out=[]
    for i,t in q:
        factors=np.array([supportScalar({'x':a},{'x':t}) if t else 1. for a in angles])
        out.append((i,t,factors[None,:,None,None]))
    return out

def compact(axes,ideal,full=False):
    # Exact nearest-point quantization of all public weights at the default
    # mitre. At other angles round the residual against the interpolated
    # drawing, rather than rounding all the overlapping source tuples.
    weights,angles,sizes=axes
    levels=layers(axes)
    table=[]
    prediction=np.zeros_like(ideal)
    for i,t,scalar in levels:
        new=ideal[:,i,:,:]-prediction[:,i,:,:]
        delta=quantize(new)
        if t is None:
            base=delta[weights.index(0),sizes.index(0)].copy()
        else:
            tol=.5 if full or angles[i]==-1 else .76
            delta[abs(new)<=tol+1e-8]=0
        if not delta.any():continue
        prediction+=scalar*delta[:,None,:,:]
        subaxes=(weights,(0.,),sizes)
        default,rows=encode(subaxes,delta[:,None,:,:])
        if t and default.any():table.append(({'TCUT':t},default))
        for axes0,d in rows:
            table.append(({**axes0,'TCUT':t} if t else axes0,d))
    err=np.max(np.abs(prediction-ideal))
    assert err<=.760001,(err,axes)
    return base,table

def coords(f,n):
    g=f['glyf'][n]
    a=[(q.x,q.y) for q in g.components] if g.isComposite() else list(getattr(g,'coordinates',[]))
    width,lsb=f['hmtx'][n]
    assert lsb==getattr(g,'xMin',0)
    return np.asarray(a+[(0,0),(width,0),(0,0),(0,0)]).flatten()

def setpoints(g,points):
    if g.isComposite():
        for q,(x,y) in zip(g.components,points):q.x,q.y=int(x),int(y)
    else:
        for i,xy in enumerate(points):g.coordinates[i]=tuple(map(int,xy))

def store_row(builder,rows):
    builder.setSupports([k for k,v in rows])
    return builder.storeDeltas([int(v) for k,v in rows])

def drawings(src,out):
    from master87 import READING_OPSZ, SMALL_OPSZ
    store=OnlineVarStoreBuilder(TAGS)
    hv=out['HVAR'].table
    assert hv.LsbMap is None and hv.RsbMap is None
    cut={src.getBestCmap()[ord(c)]:c for c in CORNERS}
    cmap = src.getBestCmap()
    isolated = {cmap[ord(c)]: (READING_OPSZ,) for c in 'kwe'}
    isolated[cmap[ord('u')]] = SMALL_OPSZ
    if not src['post'].italicAngle:
        isolated[cmap[ord('a')]] = SMALL_OPSZ
    for n in src.getGlyphOrder():
        base=coords(src,n)
        vs=src['gvar'].variations.get(n,[])
        # These corrections are already whole production units. Preserve
        # their tents separately so their extra optical knots cannot change
        # the grid fitting of other points or the advance at smaller sizes.
        direct = []
        if n in isolated:
            exact_sizes = isolated[n]
            for v in vs:
                if v.axes.get('opsz') in exact_sizes:
                    row = np.asarray(v.coordinates).flatten()
                    assert not (row % SCALE).any() and not row[-8:].any()
                    direct.append((v.axes, row // SCALE))
            vs = [v for v in vs if v.axes.get('opsz') not in exact_sizes]
        keys=tuple(key(v.axes) for v in vs)
        axes=knots(keys)
        deltas=np.asarray([v.coordinates for v in vs]).reshape(len(vs),len(base))
        ideal=field(base,keys,deltas,axes)
        target=quantize(ideal)
        if n in cut:
            for pos in np.ndindex(target.shape[:3]):
                target[pos]=fit(cut[n],ideal[pos].reshape(-1,2).round(8)).reshape(-1)
        if n in cut or len(axes[1])==1:
            default,terms=encode(axes,target)
        else:
            default,terms=compact(axes,ideal)
        terms.extend(direct)
        g=out['glyf'][n]
        setpoints(g,default[:-8].reshape(-1,2))
        assert default[-6]==out['hmtx'][n][0]
        out['gvar'].variations[n]=[TupleVariation(s,[tuple(pt) for pt in vals.reshape(-1,2).tolist()])
                                   for s,vals in terms]
        hv.AdvWidthMap.mapping[n]=store_row(store,[(s,v[-6]) for s,v in terms if v[-6]])
    hv.VarStore=store.finish()
    # A component origin and the component itself round independently.
    # Derive sidebearings again after the base glyphs are on the new grid.
    for n in out.getGlyphOrder():
        g=out['glyf'][n]
        g.recalcBounds(out['glyf'])
        out['hmtx'][n]=(out['hmtx'][n][0],getattr(g,'xMin',0))
    out['OS/2'].recalcAvgCharWidth(out)

def layout(src,out):
    old=src['GDEF'].table.VarStore
    store=OnlineVarStoreBuilder(TAGS)
    mapping={}
    for outer,d in enumerate(old.VarData):
        keys=tuple(key(old.VarRegionList.Region[i].get_support(src['fvar'].axes))
                   for i in d.VarRegionIndex)
        axes=knots(keys)
        # Group all values sharing the same regions. Anchors and kerning use
        # the same table, with their static defaults already handled by fontTools.
        data=np.asarray(d.Item,dtype=float).T
        values=quantize(field(np.zeros(d.ItemCount),keys,data,axes))
        base,terms=encode(axes,values)
        assert not base.any()
        for row in range(d.ItemCount):
            mapping[(outer<<16)+row]=store_row(store,[(s,v[row]) for s,v in terms if v[row]])
    gdef=out['GDEF'].table
    gdef.VarStore=store.finish()
    for tag in ('GPOS','GDEF'):out[tag].table.remap_device_varidxes(mapping)

def convert(src,out):
    assert src['head'].unitsPerEm==out['head'].unitsPerEm==8000
    assert tuple(a.axisTag for a in src['fvar'].axes)==TAGS
    scale_upem(out,2000)
    drawings(src,out)
    layout(src,out)

def build(src=Path('FullPrecision'),dest=Path('Fonts')):
    dest.mkdir(exist_ok=True,parents=True)
    candidates=dest.parent/'GoogleFonts'
    candidates.mkdir(exist_ok=True)
    for name in ('TynecutGrotesk','TynecutGrotesk-Italic'):
        stem=name+'-VF'
        p=src/(stem+'.ttf')
        with TTFont(p,recalcTimestamp=False) as original, TTFont(p,recalcTimestamp=False) as out:
            convert(original,out)
            save(out,dest/stem)
            filename=name+'['+','.join(sorted(TAGS))+'].ttf'
        shutil.copyfile(dest/p.name,candidates/filename)
        for ext in ('.ttf','.woff2'):
            q=dest/(stem+ext)
            with TTFont(q) as f:
                assert f['head'].unitsPerEm==2000 and f['name'].getDebugName(5)==('Version %.3f' % f['head'].fontRevision)
                print(q,q.stat().st_size,'bytes',flush=True)

if __name__=='__main__':build()
