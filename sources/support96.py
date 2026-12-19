"""Line and paragraph separators and the dotted circle for standalone accents.

Apply to either 8,000-unit source just before the production grid conversion.
Run python3 support96.py for a standalone round trip and HarfBuzz checks.
"""
from math import cos, sin, tan, radians, pi, hypot
from pathlib import Path
import json
import subprocess

from fontTools.misc.roundTools import otRound
from fontTools.otlLib import builder as otl
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import builder as vb

from core90 import Master
from family90 import append_rows, data_row
from kern76 import save

CIRCLE='uni25CC'
CY=2032
# Mark classes correspond to the type 4 subtable created in accents92.py.
# Keep the longest ogonek (1,760 units) inside the 2,150-unit descent.
HEIGHTS=(4624,-340,-368,-536)
MARKS=tuple(chr(n) for n in (0x300,0x301,0x302,0x303,0x304,0x306,0x307,0x308,
                             0x30a,0x30b,0x30c,0x326,0x327,0x328))

def ring(cx,lean,r):
    # Ten separate round dots, with the same overshoots as lowercase o.
    # Only the centre positions follow the italic slope. Each individual
    # dot is circular even at a 10 degree lean.
    pen=TTGlyphPen(None)
    for i in range(10):
        angle=2*pi*i/10
        dy=(2120-r)*cos(angle)
        x=otRound(cx+(2120-r)*sin(angle)+lean*dy)
        y=otRound(CY+dy)
        def point(n):
            a=-pi*n/8
            radius=r/cos(pi/8) if n%2 else r
            return (x+otRound(radius*cos(a)),y+otRound(radius*sin(a)))
        pen.moveTo(point(0))
        for n in range(1,16,2):
            pen.qCurveTo(point(n),point(n+1))
        pen.closePath()
    g=pen.glyph()
    g.recalcBounds(None)
    assert g.numberOfContours==10 and len(g.coordinates)==160
    return g

def apply(f):
    f.ensureDecompiled()
    assert f['head'].unitsPerEm==8000
    cmap=f.getBestCmap()
    glyf=f['glyf']
    widths=f['HVAR'].table.AdvWidthMap.mapping
    base=cmap[ord('o')]
    lean=tan(radians(-f['post'].italicAngle))
    advance=f['hmtx'][base][0]
    cx=advance//2
    static=cmap[0x0301]
    assert not data_row(f,'HVAR',widths[static])
    def add(cp,g,aw,ref,variations):
        name='uni%04X'%cp
        assert cp not in cmap and name not in glyf
        glyf[name]=g
        f['hmtx'][name]=(aw,getattr(g,'xMin',0))
        widths[name]=widths[ref]
        f['gvar'].variations[name]=variations
        for t in f['cmap'].tables:
            if t.isUnicode():t.cmap[cp]=name
    for cp in (0x2028,0x2029):
        add(cp,TTGlyphPen(None).glyph(),0,static,[])

    # Share the o advance, including all optical-size corrections. The
    # corresponding phantom and half-advance translation are exact integers.
    g=ring(cx,lean,248)
    paths=[]
    dx={}
    for region,amount in sorted(data_row(f,'HVAR',widths[base]).items()):
        if not amount:continue
        assert amount%2==0
        dx[region]=amount//2
        d=[(amount//2,0)]*len(g.coordinates)+[(0,0),(amount,0),(0,0),(0,0)]
        paths.append(TupleVariation(dict(region),d))
    for loc,r in [((-1.,-1.,0.),216),((0.,1.,1.),352)]:
        extreme=ring(cx,lean,r)
        d=list(extreme.coordinates-g.coordinates)+[(0,0)]*4
        paths.append(TupleVariation({'wght':loc},d))
    add(0x25CC,g,advance,base,paths)
    f.setGlyphOrder(glyf.glyphOrder)
    f['maxp'].numGlyphs=len(glyf.glyphOrder)
    f['GDEF'].table.GlyphClassDef.classDefs[CIRCLE]=1
    # Keep every mark on the line through the middle of the ring,
    # including when its advance changes in another optical size.
    idx=append_rows(f,'GDEF',{CIRCLE:dx})[CIRCLE]
    anchors=[otl.buildAnchor(cx+otRound(lean*(y-CY)),y,
                             deviceX=vb.buildVarDevTable(idx)) for y in HEIGHTS]
    sub,=[s for l in f['GPOS'].table.LookupList.Lookup if l.LookupType==4 for s in l.SubTable]
    assert sub.ClassCount==len(anchors) and f.getGlyphOrder()[-1]==CIRCLE
    sub.BaseCoverage.glyphs.append(CIRCLE)
    sub.BaseArray.BaseRecord.append(otl.buildBaseRecord(anchors))
    sub.BaseArray.BaseCount=len(sub.BaseArray.BaseRecord)
    os2=f['OS/2']
    os2.usLastCharIndex=max(cmap)
    os2.recalcUnicodeRanges(f)
    os2.recalcAvgCharWidth(f)

def check(path):
    with TTFont(path) as f:
        cmap=f.getBestCmap()
        scale=8000/f['head'].unitsPerEm
        lean=tan(radians(-f['post'].italicAngle))
        for cp in (0x2028,0x2029):
            name=cmap[cp]
            assert f['glyf'][name].numberOfContours==0 and f['hmtx'][name]==(0,0)
            assert not f['gvar'].variations[name]
            assert not data_row(f,'HVAR',f['HVAR'].table.AdvWidthMap.mapping[name])
        assert cmap[0x25CC]==CIRCLE and f['GDEF'].table.GlyphClassDef.classDefs[CIRCLE]==1
        sub,=[s for l in f['GPOS'].table.LookupList.Lookup if l.LookupType==4 for s in l.SubTable]
        incoming=dict(zip(sub.MarkCoverage.glyphs,sub.MarkArray.MarkRecord))
        assert CIRCLE in sub.BaseCoverage.glyphs
        labels=['◌'+c for c in MARKS]+['◌\u0327\u0301','◌\u0304\u0301']
        count=0
        for w in range(300,901,100):
            for o in (7.5,10.5,15,16):
                a=28 if o in (7.5,16) else 0
                m=Master(f,w,a,o)
                g=m.glyph('◌')
                assert abs(m.width('◌')-m.width('o'))<.01 and g.numberOfContours==10
                # Opposing dots are aligned and remain separate.
                centers=[];start=0
                for end in g.endPtsOfContours:
                    xs,ys=zip(*g.coordinates[start:end+1]); l,b,r,t=min(xs),min(ys),max(xs),max(ys)
                    assert abs((r-l)-(t-b))<=1.01
                    centers.append(((l+r)/2,(t+b)/2,(r-l)/2))
                    start=end+1
                for (x,y,r),(xx,yy,rr) in zip(centers,centers[1:]+centers[:1]):
                    assert (hypot(x-xx,y-yy)-r-rr)*scale>270
                assert abs(g.yMax*scale-4152)<5 and abs(g.yMin*scale+88)<5
                if path.suffix!='.ttf':continue
                args=['hb-shape',str(path),'--output-format=json','--variations=wght=%d,opsz=%s,TCUT=%d'%(w,o,a)]
                data=subprocess.check_output(args,input=('\n'.join(labels)+'\n').encode()).decode()
                runs=[json.loads(line) for line in data.splitlines()]
                assert len(runs)==len(labels)
                for label,run in zip(labels,runs):
                    assert len(run)==len(label) and run[0]['g']==CIRCLE
                    assert abs(m.width('◌')-run[0]['ax'])<1
                    for c,item in zip(label[1:],run[1:]):
                        assert item['g']==cmap[ord(c)] and item['ax']==0
                        if len(label)>2 and label.endswith('\u0304\u0301') and c=='\u0301':
                            assert item['dy']>run[1]['dy']+m.glyph('\u0304').yMax
                            continue
                        mark=incoming[item['g']]
                        x=(run[0]['ax']+item['dx']+mark.MarkAnchor.XCoordinate)*scale
                        y=(item['dy']+mark.MarkAnchor.YCoordinate)*scale
                        assert abs(y-HEIGHTS[mark.Class])<=2
                        assert abs(x-(m.width('◌')*scale/2+lean*(y-CY)))<=6
                        if mark.Class:
                            assert item['dy']+m.glyph(c).yMax<g.yMin
                            assert item['dy']+m.glyph(c).yMin>=-f['OS/2'].usWinDescent
                        else:assert item['dy']+m.glyph(c).yMin>g.yMax
                    count+=1
        print(path, '28 locations, zero-width separators, 10 disjoint round dots,',count,'shaped sequences',flush=True)

if __name__=='__main__':
    folder=Path('qa96/support')
    folder.mkdir(exist_ok=True,parents=True)
    for src in sorted(Path('FullPrecision').glob('*-VF.ttf')):
        with TTFont(src,recalcTimestamp=False) as f:
            apply(f)
            save(f,folder/src.stem)
    for path in sorted(folder.glob('*-VF.*')):check(path)
