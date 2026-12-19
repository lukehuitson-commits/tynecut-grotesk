"""Study 82. Refine text joins and spacing without changing display masters."""
from pathlib import Path
import math
import unicodedata
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from text81 import profile
from kern76 import add_lookup, save
from verify79 import require

def tiny_profile():
    # The k stays intact at 14px. Full relief at 12px and below.
    for support,sign in profile():
        zone=(-1,-1,-.8) if support['opsz'][1]==-1 else (-1,-.8,-.6)
        yield dict(support,opsz=zone),sign

def arches(move):
    # Arched A only. Maintain the shape of the outer diagonals and feet.
    # Open the upper counter without changing its apex. Widen the arc a
    # little more at each end to relieve the two dark corners.
    for i in range(24,49):
        move(i,4*(i-36),-116)
    for j,(dx,dy) in enumerate(zip((27,26,31,34,31,24,16,8,0),
                                     (-80,-80,-73,-64,-58,-61,-71,-80,-80))):
        move(5+j,dx,dy)
        move(21-j,-dx if j!=1 else -27,dy)

def draw(f):
    cmap=f.getBestCmap()
    gs=f.getGlyphSet(location=dict(wght=350,TCUT=0,opsz=10.5))
    for char in 'wmnhkA':
        name=cmap[ord(char)]
        g=gs[name]._getGlyphInstance()
        p=g.coordinates
        require(len(p)==dict(w=13,m=107,n=56,h=56,k=12,A=49)[char],char,'topology')
        v=[(0,0)]*(len(p)+4)
        shear=math.tan(math.radians(-f['post'].italicAngle))
        def move(i,dx,dy):
            v[i]=(round(dx+shear*dy),round(dy))
        def ease(crest,join,lift):
            # Open only the inside edge, tangent to the stem and crown.
            y=p[crest][1]
            for i in range(min(crest,join),max(crest,join)+1):
                move(i,0,lift*(y-p[i][1])/(y-p[join][1]))
        if char=='w':
            # The w is drawn with a milder lean than the ascenders.
            shear=((p[4][0]+p[5][0])/2-p[11][0])/(p[4][1]-p[11][1])
            move(11,0,80)
        elif char in 'nh':
            ease(42,54,224)
        elif char=='m':
            ease(93,105,224)
            ease(66,78,128)
            ease(93,81,128)
        elif char=='k':
            move(3,0,-48)
            move(10,0,48)
            move(9,16,40)
        elif char=='A':
            require(g.endPtsOfContours==[22,48],'arched A')
            shear*=.90  # the A uses the same reduced lean as the V
            arches(move)
        for support,sign in (tiny_profile() if char=='k' else profile()):
            f['gvar'].variations[name].append(TupleVariation(support,[(sign*x,sign*y) for x,y in v]))

def space(f):
    italic=bool(f['head'].macStyle&2)
    cmap=f.getBestCmap()
    plans={}
    def pair(a,b,d,cut=False):
        if not d:return
        plans[cmap[ord(a)],cmap[ord(b)]]=[
            (dict(s,TCUT=(-1,-1,0)) if cut else s,sign*d) for s,sign in profile()]
    # Keep punctuation adjustments off accented vowels near the mark.
    for q,y,e in [('’',-160 if italic else -224,-288),("'",-144 if italic else -192,-248)]:
        pair('y',q,y)
        if not italic:pair('e',q,e)
    def letter(c):
        return [chr(k) for k in cmap if unicodedata.normalize('NFD',chr(k))[0]==c]
    for r in letter('r'):
        for n in letter('n'):pair(r,n,104)
        pair(r,'.',-160 if italic else -320)
    pair('t','.',-40)
    # The angled F already projects towards the o at 28 degrees.
    pair('F','o',-96,cut=True)
    add_lookup(f,plans)

def build(src=Path('Fonts'),dest=Path('Fonts')):
    paths=sorted(src.glob('Tynecut*-VF.ttf'))
    require(len(paths)==4,'expected both families and italics')
    for path in paths:
        with TTFont(path) as f:
            require(f['name'].getDebugName(5)=='Version 1.081','expected Study 81')
            f.ensureDecompiled()
            draw(f)
            space(f)
            f['head'].fontRevision=1.082
            for rec in f['name'].names:
                if rec.nameID in (3,5):
                    rec.string=rec.toUnicode().replace('1.081','1.082').encode(rec.getEncoding())
            save(f,dest/path.stem)
        print('Built',path.stem,flush=True)

if __name__=='__main__':build()
