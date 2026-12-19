"""Main-master advances and optical pair deltas, in an 8000-unit em."""
import string
import unicodedata
from kern76 import add_lookup
from text81 import profile, variants

def weight_profile():
    # A real change at the default master, fading out before heavy cuts.
    k=(700-350)/(900-350)
    yield {},1
    for high in ((0,k,1),(k,1,1)):
        yield {'wght':high},-1

def display_profile():
    # Text already has its own corrected values. Interpolate the difference
    # over 14–20px without stacking a second correction at 10px or 14px.
    yield from weight_profile()
    for zone,sign in profile():
        yield zone,-sign

BEARINGS={'c':-80,'y':-80,'r':-48,'f':-48}
# The following are additive. Keep the earlier pair corrections, notably
# ll and in. The preceding glyph retains its spacing before i, including fi.
DISPLAY_RIGHT={'i':40,'l':48,'g':48}
DISPLAY_LEFT={'p':40}

# 10px only. Figures are keyed by encoded glyphs, never by tabular or
# superscript alternates. Do not tighten 43, 44, 45 or the decimal point.
TINY={
    'Kn':-224, 'rf':-64, 'Wh':-112, 'My':-80, 'An':-88, 'Le':-64,
    '01':-88, '11':-72, '21':-208, '31':-72, '41':-152,
    '51':-144, '61':-88, '71':-64, '81':-96, '91':-88,
    '13':-48, '14':-64, '17':-72, '46':-104
}

# Net changes against the prior base, including any new right bearing.
# Each entry gives the straight and fully cut values respectively.
DISPLAY={
    'ry':(-408,-488),'rv':(-232,-304),'rw':(-216,-264),
    'rf':(-208,-56),'rm':(-104,-104),'rs':(-200,-200),
    'ff':(-200,-152),'fi':(-112,-112),'fr':(-96,-96),
    'Th':(-136,-96),'I’':(-320,-320),"I'":(-320,-320),
    'in':(32,32),'ll':(32,32),'lm':(40,40),'di':(88,88),
    'ct':(-144,-144)
}
for c in string.ascii_lowercase:
    d=-312 if c in 'acdegoqs' else -272
    if c in 'mnr':d=-328
    if c in 'vw':d=-368
    if c in 'aeyz':d=-224
    if c=='g':d=-208
    DISPLAY['K'+c]=(d,d)
for c in 'vwy':
    DISPLAY['E'+c]=(-280,-280)
    DISPLAY['k'+c]=(-200,-200)

def display_pairs(italic):
    # The closer upright ry needs less correction in the sloped design.
    # Vary ff with the mitre to protect the gap between the crossbars.
    if italic:
        return {**DISPLAY, 'ry':(-360,-440), 'ff':(-160,-168)}
    return DISPLAY

def apply(f):
    # Build after the individual substitutions so Bridge T and Keel are included.
    forms=variants(f)
    def glyphs(letter,first):
        for c,names in forms.items():
            base=unicodedata.normalize('NFD',c)[0]
            if c=='ı':base='i'
            if base!=letter:continue
            if first and (c in 'ďľť' or (base=='I' and c!='I')):continue
            if not first and (c=='ř' or (base=='i' and c not in ('i','ı'))):continue
            yield from sorted(set(names))
    plans={}
    for pair,(left,right) in display_pairs(bool(f['head'].macStyle & 2)).items():
        a,b=pair
        for ga in glyphs(a,True):
            for gb in glyphs(b,False):
                lo,hi=left,right
                if a=='I' and ga!=forms[a][0]:
                    # The horizontal beams project towards the apostrophe.
                    lo,hi=-320,-192
                base=hi-BEARINGS.get(a,0)
                terms=[]
                for region,sign in display_profile():
                    terms.append((region,base*sign))
                    if lo!=hi:terms.append((dict(region,TCUT=(-1,-1,0)),(lo-hi)*sign))
                plans[ga,gb]=terms
    add_lookup(f,plans)

    # Give the narrowest text sizes their own delta. This region peaks at
    # 7.5pt, reaches zero at 10.5pt and follows the existing weight taper.
    small=[(support,sign) for support,sign in profile() if support['opsz'][1]==-1]
    tiny={}
    for (a,b),change in TINY.items():
        for ga in glyphs(a,True):
            for gb in glyphs(b,False):
                tiny[ga,gb]=[(support,sign*change) for support,sign in small]
    add_lookup(f,tiny)
