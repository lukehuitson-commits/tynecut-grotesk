"""Build the text cut after spaces80.py. Inputs are the four Study 80 VFs."""
import math
import string
import unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.otlLib import builder as ot
from kern76 import add_lookup, save
from verify79 import require

# opsz 7.5..10.5 at full strength. Return to the display drawings at 15.
# Keep Light and the new Regular fully corrected. Fade out by Bold.
def profile():
    k=(700-350)/(900-350)
    for zone in ((-1,-1,-.6),(-1,-.6,0)):
        yield {'opsz':zone},1
        for high in ((0,k,1),(k,1,1)):
            yield {'opsz':zone,'wght':high},-1

def set_regular(font):
    require(font['name'].getDebugName(5)=='Version 1.080','requires Study 80')
    require(font['head'].unitsPerEm==8000, 'em size')
    f=instantiateVariableFont(font,{'wght':(300,350,900)},inplace=True,optimize=False)
    for inst in f['fvar'].instances:
        if inst.coordinates['wght']==400:
            inst.coordinates['wght']=350
    for item in f['STAT'].table.AxisValueArray.AxisValue:
        if item.AxisIndex==0 and item.Value==400:
            item.Value=350
    require(f['OS/2'].usWeightClass==350,'weight class')
    f['head'].fontRevision=1.081
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.080','1.081').encode(rec.getEncoding())
    return f

def variants(f):
    m=f.getBestCmap()
    forms={chr(k):[name] for k,name in m.items()}
    layout=f['GSUB'].table
    for feat in layout.FeatureList.FeatureRecord:
        if feat.FeatureTag.startswith('ss'):
            for i in feat.Feature.LookupListIndex:
                for sub in layout.LookupList.Lookup[i].SubTable:
                    for char,names in forms.items():
                        if names[0] in sub.mapping:names.append(sub.mapping[names[0]])
    return forms

def ink(f,forms):
    gs=f.getGlyphSet(location=dict(wght=350,TCUT=0,opsz=10.5))
    slant=math.tan(math.radians(-f['post'].italicAngle))
    # The single-storey italic a is built on d before this optical pass.
    # Give its bowl the same relief. Upright a has a different construction.
    bowls='bdpqg'+('a' if f['post'].italicAngle else '')
    for c in bowls+'rztA':
        for name in forms[c]:
            glyph=gs[name]._getGlyphInstance()
            pts=glyph.coordinates
            v=[(0,0)]*(len(pts)+4)
            def move(i,dx,dy=0):
                v[i]=(round(dx+slant*dy),round(dy))
            def x(i):
                return pts[i][0]-slant*pts[i][1]
            if c=='t':
                require(len(pts)==38,'t topology')
                # Keep the bottom edge flat and the two cut ends parallel.
                # The default TCUT=28 needs an extra horizontal correction.
                move(13,16,40)
                move(22,-16,40)
                move(16,16)
                move(19,-16)
                slide=round(40*math.tan(math.radians(28)))
                move(14,-slide,40)
                move(21,-slide,40)
            elif c=='A':
                # Retain the silhouette and both foot tangents. Open the
                # top of the counter and ease the crossbar into each leg.
                if glyph.endPtsOfContours==[22,48]:
                    move(23,0,96)
                    for i in range(24,49):
                        u=(i-36)/12
                        move(i,40*u,-16-48*(u*u-(i%2)/144))
                    for j,q in enumerate((0,0,.35,.84,1,.84,.45,0,0)):
                        move(5+j,41.6*q,48*q)
                        move(21-j,-41.6*q,48*q)
                else:
                    require(glyph.endPtsOfContours==[7,10],'A topology')
                    move(10,0,96)
                    move(8,-40,-40)
                    move(9,40,-40)
                    move(5,16,32)
                    move(6,-16,32)
            elif c in bowls:
                if c=='g':
                    require(glyph.endPtsOfContours==[101,150],c,'counter topology')
                    start,pole=102,114
                else:
                    require(glyph.endPtsOfContours==[40,76],c,'counter topology')
                    start,pole=41,(50 if c in 'adq' else 68)
                axis=x(start)
                radius=x(pole)-axis
                for i in range(start,len(pts)):
                    t=(x(i)-axis)/radius
                    if 0<t<1:move(i,radius*.96*t*t*(1-t))
            elif c=='r':
                require(len(pts)==31,'r topology')
                top,base=pts[17][1],pts[29][1]
                for i in range(16,30):
                    move(i,0,16+112*(top-pts[i][1])/(top-base))
            elif c=='z':
                require(len(pts)==10,'z topology')
                move(2,48)
                move(7,-48)
            require(any(a or b for a,b in v),name,'empty ink adjustment')
            for region,sign in profile():
                f['gvar'].variations[name].append(TupleVariation(region,[(a*sign,b*sign) for a,b in v]))

                if c=='t':
                    u=[(0,0)]*len(v)
                    u[14]=u[21]=(sign*slide,0)
                    f['gvar'].variations[name].append(TupleVariation(dict(region,TCUT=(-1,-1,0)),u))

def spacing(f,forms):
    def delta(amount):
        return [(region,amount*sign) for region,sign in profile()]
    # A single class adjustment covers lowercase text and initial capitals.
    # Leave words, numbers, and cap-to-cap spacing alone. Preserve the wider
    # clearances for overhanging carons and the marked, narrow lowercase i.
    left,right=set(),set()
    groups={}
    for c,names in forms.items():
        base=unicodedata.normalize('NFD',c)[0]
        if base not in string.ascii_letters+'ÆæŒœØøŁłßıȷ':continue
        if c not in 'ďľĽť':left.update(names)
        if c.islower() and (base!='i' or c=='i'):right.update(names)
        groups.setdefault(base,set()).update(names)
    aa=forms['a'][0]
    add_lookup(f,{(aa,aa):delta(-48)})
    lk=f['GPOS'].table.LookupList.Lookup[-1]
    value=lk.SubTable[0].PairSet[0].PairValueRecord[0].Value1
    classes={(tuple(sorted(left)),tuple(sorted(right))):(value,None)}
    lk.SubTable=[ot.buildPairPosClassesSubtable(classes,f.getReverseGlyphMap())]
    lk.SubTableCount=1

    bridge='Bridge' in f['name'].getDebugName(1)
    italic=bool(f['head'].macStyle&2)
    beam=0 if bridge else 1
    beams={n[beam] for c,n in forms.items() if unicodedata.normalize('NFD',c)[0]=='I'}
    special={}
    for a in groups['A']:
        for b in groups['t']:special[a,b]=delta(-192)
    for i,a in enumerate(forms['I']):
        # Give the beam and the plain stem different clearances. Accented
        # capitals keep their existing room for the mark near punctuation.
        special[a,forms['’'][0]]=delta(-176 if i==beam and not italic else -96)
        special[a,forms["'"][0]]=delta(-112 if i==beam and not italic else -72)
    for a in groups['I']:
        for b in groups['n']:
            special[a,b]=delta(-296 if a in beams else -80)
    for a in groups['r']:
        for b in groups['y']:special[a,b]=delta(-80)
    # The approved trial used frozen 400 advances. At 350, 104 of the
    # 160 units are already gone and the class above accounts for 48 more.
    special[forms['f'][0],forms['i'][0]]=delta(-8)
    add_lookup(f,special)

def build(src=Path('Fonts'),dest=Path('Fonts')):
    paths=sorted(src.glob('Tynecut*-VF.ttf'))
    require(len(paths)==4,'expected four variable fonts')
    for path in paths:
        with TTFont(path) as original:
            original.ensureDecompiled()
            f=set_regular(original)
            forms=variants(f)
            ink(f,forms)
            spacing(f,forms)
            save(f,dest/path.stem)
        print('Built',path.name,flush=True)

if __name__=='__main__':build()
