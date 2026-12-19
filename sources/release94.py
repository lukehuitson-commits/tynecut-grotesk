"""Apply release metadata to both Study 93 variable designs. No outline changes."""
from pathlib import Path
import shutil
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._f_v_a_r import NamedInstance
from fontTools.otlLib.builder import buildStatTable
from kern76 import save

WEIGHTS = {300:'Light',400:'Regular',500:'Medium',600:'SemiBold',
           700:'Bold',800:'ExtraBold',900:'Black'}
# F2Dot14 knots calibrated against the old instance locations in HarfBuzz.
# Keep the original normalized variation space, including all layout deltas.
WEIGHT_MAP = {-1:-1,0:0,.2:1490/16384,.4:5959/16384,.6:10425/16384,
              .8:13405/16384,1:1}
# The display drawing begins at 15pt (20 CSS px), also used at the 16pt default.
# Extra knots preserve half-point positions despite F2Dot14 rounding.
OPTICAL_MAP = {x/16384:y/16384 for x,y in [
    (-16384,-16384),(-10601,-9830),(-7710,-6553),(-4819,-3277),
    (-1928,0),(0,0),(16384,16384)]}

def setname(names, key, label):
    for pid,eid,lid in [(3,1,0x409),(1,0,0)]:
        names.setName(label,key,pid,eid,lid)

def apply(f,italic):
    n=f['name']
    fv=f['fvar']
    axes={a.axisTag:a for a in fv.axes}
    assert n.getDebugName(5)=='Version 1.100'
    assert axes['wght'].defaultValue==350 and axes['opsz'].defaultValue==15
    axes['wght'].defaultValue=400
    axes['opsz'].defaultValue=axes['opsz'].maxValue=16
    f['avar'].segments['wght']=dict(WEIGHT_MAP)
    f['avar'].segments['opsz']=dict(OPTICAL_MAP)
    setname(n,9,'Luke Huitson')
    setname(n,axes['opsz'].axisNameID,'Optical Size')
    # Discard the previous optical menu labels, retaining all feature names.
    for key in (269,270,271):n.removeNames(nameID=key)
    def label(text):
        i=next((rec.nameID for rec in n.names if rec.toUnicode()==text),None)
        if i is None:i=max(rec.nameID for rec in n.names)+1
        setname(n,i,text)
        return i
    fv.instances=[]
    vals=[]
    for w,wt in WEIGHTS.items():
        title=('Italic' if w==400 else wt+' Italic') if italic else wt
        i=NamedInstance()
        i.subfamilyNameID=label(title)
        i.postscriptNameID=label('TynecutGrotesk-'+title.replace(' ',''))
        i.coordinates=dict(wght=w,TCUT=28,opsz=16)
        fv.instances.append(i)
        v=dict(value=w,name=label(wt))
        if w==400:v.update(flags=2,linkedValue=700)
        vals.append(v)
    slope=dict(value=1,name=label('Italic')) if italic else dict(value=0,name=label('Roman'),flags=2,linkedValue=1)
    buildStatTable(f,[
        dict(tag='wght',name=axes['wght'].axisNameID,values=vals),
        dict(tag='TCUT',name=axes['TCUT'].axisNameID,values=[
            dict(value=0,name=label('Straight')),dict(value=28,name=label('Tyne 1928'),flags=2)]),
        dict(tag='opsz',name=axes['opsz'].axisNameID,values=[
            dict(value=o,name=label(str(o)+'pt')) for o in (8,9,10,11,12,14,16)]),
        dict(tag='ital',name=label('Italic'),values=[slope])
    ],elidedFallbackName=label('Regular'))
    os2=f['OS/2']
    assert os2.fsType==4 and os2.version==3
    os2.version=4
    os2.usWeightClass=400
    os2.fsSelection=0x180 | (1 if italic else 0x40)
    os2.recalcCodePageRanges(f)
    os2.recalcAvgCharWidth(f)
    # Use the same 1.2em line metrics in both styles. Windows clipping bounds
    # include the measured stacked-accent maximum of 9408, plus a small margin.
    os2.sTypoAscender=f['hhea'].ascent=7520
    os2.sTypoDescender=f['hhea'].descent=-2080
    os2.sTypoLineGap=f['hhea'].lineGap=0
    os2.usWinAscent=9440
    os2.usWinDescent=max(2150,abs(f['head'].yMin))
    f['gasp']=newTable('gasp')
    f['gasp'].version=1
    f['gasp'].gaspRange={65535:15}
    f['meta']=newTable('meta')
    f['meta'].data={'dlng':'Latn','slng':'Latn'}

def build(src=Path('Fonts'),dest=Path('Fonts')):
    dest.mkdir(exist_ok=True)
    candidates=dest.parent/'GoogleFonts'
    candidates.mkdir(exist_ok=True)
    for italic in (False,True):
        prefix='TynecutGrotesk'+('-Italic' if italic else '')
        base=prefix+'-VF'
        with TTFont(src/(base+'.ttf'),recalcTimestamp=False) as f:
            apply(f,italic)
            save(f,dest/base)
            filename=prefix+'['+','.join(sorted(a.axisTag for a in f['fvar'].axes))+'].ttf'
        shutil.copyfile(dest/(base+'.ttf'),candidates/filename)
        for suffix in ('.ttf','.woff2'):
            with TTFont(dest/(base+suffix)) as font:
                assert font['OS/2'].usWeightClass==400
                assert font['OS/2'].fsType==4
                assert font['name'].getDebugName(5)=='Version 1.100'
                assert font['gasp'].gaspRange=={65535:15}
                assert len(font['fvar'].instances)==7
                assert [a.axisTag for a in font['fvar'].axes]==['wght','TCUT','opsz']
                print(base+suffix,font['OS/2'].xAvgCharWidth,filename)
if __name__=='__main__':build()
