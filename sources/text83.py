"""Refine W, k, both forms of K, the y fork and spacing in the existing text cut."""
from pathlib import Path
import math,string,unicodedata
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from kern76 import save
from text81 import profile,variants
from verify79 import require

def pair_values(italic):
    # 8000 units/em. Each triple is the 14px value, additional correction
    # at 10px, and additional correction for the straight cut, respectively.
    values={}
    def set_for(a,letters,base,tiny=0,straight=0):
        for b in letters:
            values[a+b]=(base,tiny,straight)
    # Do not reduce rn, whose distinct forms need the extra breathing room.
    set_for('r','bcdeghkmopqrux',-64)
    set_for('r','ail',-96)
    set_for('r','y',-88 if italic else -112)
    set_for('r','w',-112 if italic else -128)
    set_for('r','v',-128 if italic else -144)
    set_for('r','s',-120 if italic else -144)
    set_for('r','f',-48,-32,-80)

    # Allow for the existing heavy kern on Ke and Ky. Apply the same
    # right-hand treatment to both forms of K, including ss15.
    set_for('K',string.ascii_lowercase,-192)
    set_for('K','mnr',-248)
    set_for('K','vw',-288)
    set_for('K','aeyz',-128)
    set_for('k',string.ascii_lowercase,-112)
    set_for('k','in',-144,-16)
    set_for('k','vwy',-176)
    set_for('k','z',-64)

    # The f and t crossbars limit how far the stems can approach.
    set_for('f','f',-72,-24,-32)
    set_for('f','i',-120,-24)
    set_for('f','r',-88,-24)
    set_for('c','t',-88)
    set_for('t','t',-48,0,-32)
    set_for('T','h',-72,-40,-32)
    set_for('E','v',-96)
    # Only ease close runs of stems and the specific lo and ju pairs.
    set_for('l','bilhkn',32)
    set_for('l','m',56,-16)
    set_for('l','o',24)
    set_for('d','i',64,-16)
    set_for('j','u',48)
    return values

def spacing(f,forms,italic,values=None):
    from kern76 import add_lookup
    from fontTools.otlLib import builder as ot
    if values is None:values=pair_values(italic)
    # Each class includes the matching precomposed glyphs. Leave the narrow
    # accented i, overhanging carons and all punctuation untouched.
    def classes(left):
        groups={}
        for char,names in forms.items():
            base=unicodedata.normalize('NFD',char)[0]
            if left and char in 'ďľť':continue
            if not left and (char=='ř' or (base=='i' and char!='i')):continue
            if char=='ı':base='i'
            if base in string.ascii_letters:
                groups.setdefault(base,[]).extend(names)
        return {c:tuple(sorted(set(names))) for c,names in groups.items()}

    # Build the same regions as the outlines. The first optical region
    # peaks at 10px and has faded completely by 14px.
    def terms(amount):
        base,tiny,straight=amount
        for region,sign in profile():
            yield region,sign*(base+(tiny if region['opsz'][1]==-1 else 0))
            if straight:
                yield dict(region,TCUT=(-1,-1,0)),sign*straight

    left,right=classes(True),classes(False)
    plans={(left[a][0],right[b][0]):list(terms(v)) for (a,b),v in values.items()}
    add_lookup(f,plans)
    lookup=f['GPOS'].table.LookupList.Lookup[-1]
    sub=lookup.SubTable[0]
    rows={(name,item.SecondGlyph):item.Value1 for name,row in zip(sub.Coverage.glyphs,sub.PairSet)
          for item in row.PairValueRecord}
    pairs={(left[a],right[b]):(rows[left[a][0],right[b][0]],None) for a,b in values}
    lookup.SubTable=[ot.buildPairPosClassesSubtable(pairs,f.getReverseGlyphMap())]
    lookup.SubTableCount=1

def adjust(f):
    require(f['name'].getDebugName(5)=='Version 1.082','expected Study 82')
    forms=variants(f)
    italic=bool(f['head'].macStyle & 2)
    lean=math.tan(math.radians(-f['post'].italicAngle))
    require(len(forms['K'])==2,'both native and ss15 K required')
    for char in 'WkKy':
        for name in forms[char]:
            pts=f['glyf'][name].coordinates
            n=len(pts)
            shear=lean*(.90 if char in 'Wy' else 1)
            v=[(0,0)]*(n+4)
            def move(i,dx,dy):
                v[i]=(round(dx+shear*dy),dy)
            if char=='W':
                # Ease the two lower joins and give the centre more space.
                require(n==13,'W topology')
                move(3,0,-128)
                move(6,0,-128)
                move(11,0,192)
            elif char=='k':
                # A mild correction through 14px. The extra relief that
                # already exists below 14px is left in place.
                require(n==12,'k topology')
                move(3,0,-48)
                move(10,0,48)
                move(9,16,40)
            elif char=='K':
                # Both fonts carry both forms and swap them with ss15.
                if n==13:  # Bridge Keel
                    move(3,0,-30)
                    move(4,-8,-30)
                    move(7,-72,-64 if italic else 0)
                    move(10,0,30)
                    move(11,0,30)
                else:      # Standard K
                    require(n==12,'K topology')
                    move(3,0,-72)
                    move(6,-56,-64 if italic else 0)
                    move(9,16,56)
                    move(10,0,72)
            else:
                require(n==8,'y topology')
                move(4,0,-96)
            for region,sign in profile():
                deltas=[(dx*sign,dy*sign) for dx,dy in v]
                f['gvar'].variations[name].append(TupleVariation(region,deltas))
    spacing(f,forms,italic)
    f['head'].fontRevision=1.083
    for rec in f['name'].names:
        if rec.nameID in (3,5):
            rec.string=rec.toUnicode().replace('1.082','1.083').encode(rec.getEncoding())

def build(src=Path('Fonts'),dest=Path('Fonts')):
    paths=sorted(src.glob('Tynecut*-VF.ttf'))
    require(len(paths)==4,'expected four faces')
    for path in paths:
        with TTFont(path) as f:
            f.ensureDecompiled()
            adjust(f)
            save(f,dest/path.stem)
        print('Built',path.stem,flush=True)
if __name__=='__main__':build()
