"""Make room for accented letters following T or Y without touching the bare pairs."""
from unicodedata import normalize
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.varLib.models import VariationModel
from fontTools.misc.roundTools import otRound
from family90 import append_rows,support_key
from core90 import grid

# Supplementary advance in 8000 UPM for each capital. Rows give cut,
# display adjustments, then text adjustments, in ascending weight order.
# The tighter of the upright/italic scanline gaps sets a shared correction.
# Bridge needs a separate 21-degree knot because the arc clears the mark
# differently at intermediate cuts. Its Tẑ already clears without help.
WEIGHTS=(300,350,500,700,900)
PROFILES = {
    ('Y', 'ẽ'): (
        ( 0, (  0,  0,  0,192,320), (  0,  0,  0,168,296)),
        (28, (  0,  0,  0,176,232), (  0,  0,  0,144,208)),
    ),
    ('T', 'ȳ'): (
        ( 0, ( 64, 64, 64,  0,  0), ( 64, 64, 64,  0,  0)),
        (28, (216,256,288,128, 24), (192,224,248, 88,  0)),
    ),
    ('T', 'ṙ'): (
        ( 0, (432,432,432,328,240), (312,304,304,152, 64)),
        (28, (576,544,496,304,120), (432,416,360,128,  0)),
    ),
    ('T', 'ṽ'): (
        ( 0, ( 80,128,144, 56,  0), ( 64,112,136, 16,  0)),
        (28, (240,312,376,272,112), (192,272,320,248, 80)),
    ),
    ('T', 'ẑ'): (
        ( 0, (  0,  0,  8, 96, 40), (  0,  0,  0,  0,  0)),
        (28, (  0, 80,232,344,224), (  0,  0, 88,216,152)),
    ),
    ('T', 'ẽ'): (
        ( 0, ( 16,112,192,288,288), ( 16,120,192,256,256)),
        (28, (176,304,416,504,440), (144,272,376,488,408)),
    ),
    ('T.bridge', 'ȳ'): (
        ( 0, (  0,  0,  0,  0,  0), (  0,  0,  0,  0,  0)),
        (21, (  0,  0,  0,  0,  0), (  0,  0,  0,  0,  0)),
        (28, (208,240,280,224,248), (208,248,272,184,208)),
    ),
    ('T.bridge', 'ṙ'): (
        ( 0, ( 16,  0,  0,  0,  0), (  0,  0,  0,  0,  0)),
        (21, (112,144,168,104, 56), (  0, 16, 32,  0,  0)),
        (28, (576,608,640,584,552), (448,480,504,408,376)),
    ),
    ('T.bridge', 'ṽ'): (
        ( 0, ( 24,  0,  0,  0,  0), ( 32,  0,  0,  0,  0)),
        (21, (  0, 16, 48, 16,  0), (  0, 16, 48,  0,  0)),
        (28, (144,200,248,224,216), (152,200,240,184,176)),
    ),
    ('T.bridge', 'ẽ'): (
        ( 0, (  8, 64,120,208,200), ( 32, 80,136,176,176)),
        (21, (  0, 80,168,320,368), ( 16,104,184,288,336)),
        (28, (112,216,320,480,544), (136,240,328,456,520)),
    ),
}

def apply(f):
    names=f.getBestCmap()
    reverse=f.getReverseGlyphMap()
    table=f['GPOS'].table
    kern,=[r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag=='kern']
    defaults={}
    rows={}
    for key,series in PROFILES.items():
        samples=[(grid(f,(w,t,o)),value)
                 for t,display,text in series
                 for o,values in [(15,display),(7.5,text)]
                 for w,value in zip(WEIGHTS,values)]
        vm=VariationModel([loc for loc,v in samples],axisOrder=['wght','TCUT','opsz'])
        deltas=vm.getDeltas([v for loc,v in samples],round=otRound)
        defaults[key]=deltas[0]
        rows[key]={support_key(loc):d for loc,d in zip(vm.supports[1:],deltas[1:]) if d}
    ids=append_rows(f,'GDEF',rows)
    def add(lookup):
        idx=len(table.LookupList.Lookup)
        table.LookupList.Lookup.append(lookup)
        table.LookupList.LookupCount=idx+1
        return idx
    subtables=[]
    for key in PROFILES:
        capital,letter=key
        cap=names[ord(capital[0])]+capital[1:]
        base,mark=[names[ord(c)] for c in normalize('NFD',letter)]
        value=otl.buildValue({'XAdvance':defaults[key],
                              'XAdvDevice':vb.buildVarDevTable(ids[key])})
        idx=add(otl.buildLookup(otl.buildSinglePos({cap:value},reverse)))
        st=ot.ChainContextPos()
        st.Format=3
        st.BacktrackCoverage=[]
        st.BacktrackGlyphCount=0
        st.InputCoverage=[otl.buildCoverage([cap],reverse)]
        st.InputGlyphCount=1
        st.LookAheadCoverage=[otl.buildCoverage([glyph],reverse) for glyph in (base,mark)]
        st.LookAheadGlyphCount=2
        rec=ot.PosLookupRecord()
        rec.SequenceIndex=0
        rec.LookupListIndex=idx
        st.PosLookupRecord=[rec]
        st.PosCount=1
        subtables.append(st)
    # Only the context dispatcher is in kern. The private advance lookups
    # are invoked when all three glyphs match, never on a lone capital.
    kern.LookupListIndex.append(add(otl.buildLookup(subtables)))
    kern.LookupCount=len(kern.LookupListIndex)
