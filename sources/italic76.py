"""Tynecut italic drawing and optical corrections. All coordinates are 8000 UPM.
Called by kern76.py after the upright drawing and variation layers are in place.
"""
from pathlib import Path
import math,sys,copy
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.varLib.models import VariationModel, supportScalar
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import buildStatTable
from fontTools.misc.fixedTools import floatToFixedToFloat
sys.path.insert(0,str(Path(__file__).resolve().parent/'source'))
from latin67 import uni, LETTERS, MARKS, composite

ANGLE=10
K=math.tan(math.radians(ANGLE))
PIVOT=2032
F_EXTENSION=1200
WEIGHTS={300:'Light',400:'Regular',700:'Bold',900:'Black'}
def metadata(f):
    names=f['name']
    family=names.getDebugName(1)
    ps=family.replace(' ','')
    for rec in list(names.names):
        text={2:'Italic',3:ps+'-Italic-1.076',4:family+' Italic',5:'Version 1.076',6:ps+'-Italic'}.get(rec.nameID)
        if text:rec.string=text.encode(rec.getEncoding())
    for i in f['fvar'].instances:
        w=int(i.coordinates['wght'])
        label='Italic' if w==400 else WEIGHTS[w]+' Italic'
        i.subfamilyNameID=2 if w==400 else names.addName(label)
        i.postscriptNameID=6 if w==400 else names.addName(ps+'-'+label.replace(' ',''))
    # STAT describes a fixed style alongside the three continuous axes.
    buildStatTable(f,[
        dict(tag='wght',name='Weight',values=[dict(value=w,name=n,flags=2 if w==400 else 0,**({'linkedValue':700} if w==400 else {})) for w,n in WEIGHTS.items()]),
        dict(tag='TCUT',name='Mitre',values=[dict(value=0,name='Straight'),dict(value=28,name='Tyne 1928',flags=2)]),
        dict(tag='opsz',name='Optical size',values=[dict(value=7.5,name='Small text'),dict(value=10.5,name='Text'),dict(value=15,name='Display',flags=2)]),
        dict(tag='ital',name='Italic',values=[dict(value=1,name='Italic')])
    ],elidedFallbackName='Italic')
    f['head'].fontRevision=1.076
    f['head'].macStyle=(f['head'].macStyle & ~1)|2
    os=f['OS/2']
    os.fsSelection=(os.fsSelection & ~(32|64|512))|1
    f['post'].italicAngle=-ANGLE
    f['hhea'].caretSlopeRise=8000
    f['hhea'].caretSlopeRun=otRound(8000*K)
    f['hhea'].caretOffset=-otRound(K*PIVOT)

def single_storey(f):
    # The d has the right foot and the q has the correct upper join. Reflect
    # the bottom mitre in the x-height centreline, including its deltas.
    a,d=uni('a'),uni('d')
    gl=f['glyf'];v=f['gvar'].variations;mt=f['hmtx'].metrics
    gl[a]=copy.deepcopy(gl[d]);v[a]=copy.deepcopy(v[d])
    def top(z,level):
        for i,j in [(28,31),(29,30)]:
            z[i]=(z[j][0],level-z[j][1])
    top(gl[a].coordinates,4064)
    for t in v[a]:top(t.coordinates,0)
    gl[a].recalcBounds(gl)
    old=mt[a][0]
    mt[a]=mt[d]
    widthmap=f['HVAR'].table.AdvWidthMap.mapping
    widthmap[a]=widthmap[d]
    def install(c,n,g,metric,variations,base):
        gl[n]=g;mt[n]=metric;v[n]=variations;widthmap[n]=widthmap[base]
    marks={(shape,False):uni(chr(cp)) for cp,shape in MARKS.items()}
    for c,base,shape in LETTERS:
        if base=='a':composite(f,install,c,base,shape,a,False,marks)
    for look in f['GPOS'].table.LookupList.Lookup:
        if look.LookupType!=4:continue
        for st in look.SubTable:
            for n,record in zip(st.BaseCoverage.glyphs,st.BaseArray.BaseRecord):
                if n==a or (gl[n].isComposite() and gl[n].components[0].glyphName==a):
                    for i,anchor in enumerate(record.BaseAnchor):
                        if anchor:anchor.XCoordinate+=otRound((mt[a][0]-old)*(.79 if i==2 else .5))
    z=gl[uni('f')].coordinates
    for i in (0,37):
        x,y=z[i];z[i]=x,y-F_EXTENSION

# Free curves use a gentler inclination than the stems. Anchor the optical
# correction on the centre of each bowl to keep capitals on the same axis.
ROUNDS={**{c:(.67,2032) for c in 'oø'},**{c:(.70,2800) for c in 'OØCGQ0'},
        **{c:(.80,2032) for c in 'ces'},**{c:(.82,2800) for c in 'S3689'},
        **{c:(.90,2800) for c in 'AVWXY'},**{c:(.90,2032) for c in 'vwxy'},
        '&':(.84,2800),'@':(.78,2100),'æ':(.87,2032),'œ':(.80,2032)}
DOTS={'i':[1],'j':[1],'.':[0],':':[0,1],'…':[0,1,2],'·':[0],'•':[0],'?':[0],'!':[0],
      '\u0307':[0],'\u0308':[0,1],'\u030a':[0,1],'%':[0,1,2,3],'accent.dieresis.narrow':[0,1]}
def affine(c,g,z,base):
    factor,pole=ROUNDS.get(c,(1,0))
    dy=[y*factor+(1-factor)*pole*base for x,y in z]
    for contour in DOTS.get(c,[]):
        i=g.endPtsOfContours[contour-1]+1 if contour else 0
        j=g.endPtsOfContours[contour]+1
        # Opposed extrema translate by the same amount in every tuple.
        ys=[y for x,y in z[i:j]]
        # The Bridge bullet is a nut. Translate its hole together with
        # the hexagon, including when interpolating the master deltas.
        if c=='•':j=len(z)
        dy[i:j]=[(max(ys)+min(ys))*.5]*(j-i)
    return GlyphCoordinates([(otRound(x+K*(d-base*PIVOT)),y) for (x,y),d in zip(z,dy)])

# Nonlinear edits are made at every relevant master and converted back into
# compatible variation deltas. Pure optical spacing stays in its own tuples.
GRID=[dict(wght=w,TCUT=t,opsz=o) for w in (400,300,700,900)
      for t in (28,26,24,21,18,15,12,9,6,3,0) for o in (15,7.5)]
def norm(d):
    w=d['wght'];v=((w-400)/(500 if w>=400 else 100),(d['TCUT']-28)/28,(d['opsz']-15)/7.5)
    return {k:floatToFixedToFloat(x,14) for k,x in zip(('wght','TCUT','opsz'),v) if x}
LOCS=[norm(d) for d in GRID]
MODEL=VariationModel(LOCS,axisOrder=['wght','TCUT','opsz'])
def recut(c,g,z,angle):
    # Stem tips keep their overshoot. Move the other end of each cut along
    # its own flank so it retains the mitre angle when the stem inclines.
    pts=affine(c,g,z,1)
    if c in 'abdqp':
        side=1 if c in 'adq' else -1
        stem=z[28 if c in 'ad' else 39 if c=='q' else 13 if c=='b' else 2][0]
        reach=max(abs(x-stem) for x,y in z)
        for i,(x,y) in enumerate(z):
            relative=max(0,min(1,side*(stem-x)/(.74*reach)))
            ease=relative*relative*(3-2*relative)
            pts[i]=(otRound(pts[i][0]-.30*K*(y-2032)*ease),y)
    slope=math.tan(math.radians(angle))
    if not slope:return pts
    start=0
    for end in g.endPtsOfContours:
        for i in range(start,end+1):
            j=start if i==end else i+1
            if not (g.flags[i]&1 and g.flags[j]&1):continue
            x,y=z[i];u,v=z[j]
            dx=u-x;dy=v-y
            if abs(dx)>300 and abs(abs(dy)-slope*abs(dx))<3:
                before=end if i==start else i-1
                after=start if j==end else j+1
                if abs(z[before][0]-x)>2 or abs(z[after][0]-u)>2:continue
                top=(y+v)>4000
                tip,heel=(i,j) if (y>v)==top else (j,i)
                m=dy/dx
                delta=m*(z[heel][0]-z[tip][0])/(1-K*m)
                yh=otRound(z[tip][1]+delta)
                pts[heel]=(otRound(z[heel][0]+K*(yh-PIVOT)),yh)
            elif abs(dy)>270 and abs(abs(dx)-slope*abs(dy))<3 and c in 'ftzTEFZL':
                # Put the extra reach mostly inside the crossbar to protect
                # space between neighbouring letters, notably ff and te.
                lo,hi=(i,j) if dy>0 else (j,i)
                left=z[hi][0]<g.xMin+(g.xMax-g.xMin)*.45
                offset=abs(dy)*K*angle/28
                share=.90 if left else .10
                for index,adjust in ((lo,offset*share),(hi,-offset*(1-share))):
                    px,py=pts[index];pts[index]=otRound(px+adjust),py
        start=end+1
    return pts

def corrected(c,g,vs):
    samples=[]
    for loc,args in zip(LOCS,GRID):
        z=g.coordinates.copy()
        for t in vs:
            q=supportScalar(loc,t.axes)
            if not q:continue
            delta=GlyphCoordinates(t.coordinates[:-4])
            if q!=1:delta*=q
            z+=delta
        z.toInt()
        samples.append(recut(c,g,z,args['TCUT'])-affine(c,g,z,1))
    deltas=MODEL.getDeltas(samples,round=lambda v:GlyphCoordinates([(otRound(x),otRound(y)) for x,y in v]))
    corrections=[TupleVariation(s,list(d)+[(0,0)]*4) for s,d in zip(MODEL.supports[1:],deltas[1:]) if any(x or y for x,y in d)]
    return deltas[0],corrections

def draw(f):
    f.ensureDecompiled()
    assert f['head'].unitsPerEm==8000
    single_storey(f)
    gl=f['glyf'];vs=f['gvar'].variations
    chars={n:chr(cp) for cp,n in f.getBestCmap().items()}
    for name in f.getGlyphOrder():
        g=gl[name]
        if not g.numberOfContours or g.isComposite():continue
        c=chars.get(name,name)
        if c=='.notdef':c='X'
        if name.endswith(('.strut','.camber','.beam','.spanA','.truss')):c=chr(int(name[3:7],16))
        tweak=c in set('abdqpftzTEFZLhinjklmruıȷgHIBRPKNDM')
        if tweak:base,changes=corrected(c,g,vs[name])
        g.coordinates=affine(c,g,g.coordinates,1)
        if tweak:g.coordinates+=base
        for t in vs[name]:
            assert None not in t.coordinates
            t.coordinates=list(affine(c,g,t.coordinates[:-4],0))+t.coordinates[-4:]
        if tweak:vs[name].extend(changes)
        g.recalcBounds(gl)
        f['hmtx'][name]=f['hmtx'][name][0],g.xMin
    for name in f.getGlyphOrder():
        g=gl[name]
        if not g.isComposite():continue
        for comp in g.components:
            assert not hasattr(comp,'transform')
            comp.x+=otRound(K*comp.y)
        for t in vs[name]:
            assert all(y==0 for x,y in t.coordinates[:-4])
        g.recalcBounds(gl)
        f['hmtx'][name]=f['hmtx'][name][0],g.xMin
    # Base and combining mark both get the same origin shift. Their
    # difference therefore matches the static composite component offset.
    seen=set()
    for lookup in f['GPOS'].table.LookupList.Lookup:
        if lookup.LookupType!=4:continue
        for st in lookup.SubTable:
            anchors=[a for row in st.BaseArray.BaseRecord for a in row.BaseAnchor]+[r.MarkAnchor for r in st.MarkArray.MarkRecord]
            for a in anchors:
                if a and id(a) not in seen:
                    assert a.Format==1
                    a.XCoordinate+=otRound(K*(a.YCoordinate-PIVOT))
                    seen.add(id(a))
    metadata(f)
