"""Study 93. Add variable kerning to plain upright T before lowercase."""
from itertools import product
from pathlib import Path
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otl
from fontTools.varLib import builder as vb
from fontTools.varLib.models import VariationModel
from core90 import grid
from family90 import append_rows,support_key
from kern76 import save

WEIGHTS=(300,350,500,700,900)
# Positive magnitudes tighten the existing kern, in an 8000-unit em.
# Each class has a separate 0 and 28 degree row. Keep the small-size
# correction modest, particularly in Black with the shallowest clearance.
GROUPS={
    'y': ((248,248,248,216,152),(280,288,296,264,184)),
    'wv':((272,272,272,248,208),(304,312,320,296,232)),
    'ace':((232,232,232,208,152),)*2,
    'o':  ((136,136,136,120,88),)*2,
    's':  ((192,192,192,168,120),)*2,
    'u':  ((208,208,208,184,144),(232,240,248,216,160)),
    'r':  ((136,136,136,112,80),(168,176,184,160,104)),
}

def contextual(reverse,inputs,marks,index=None):
    sub=ot.ChainContextPos()
    sub.Format=3
    sub.BacktrackCoverage=[]
    sub.InputCoverage=[otl.buildCoverage(group,reverse) for group in inputs]
    sub.LookAheadCoverage=[otl.buildCoverage(marks,reverse)] if marks else []
    sub.PosLookupRecord=[]
    if index is not None:
        rec=ot.PosLookupRecord()
        rec.SequenceIndex=0
        rec.LookupListIndex=index
        sub.PosLookupRecord=[rec]
    sub.BacktrackGlyphCount=0
    sub.InputGlyphCount=len(sub.InputCoverage)
    sub.LookAheadGlyphCount=len(sub.LookAheadCoverage)
    sub.PosCount=len(sub.PosLookupRecord)
    return sub

def apply(f):
    f.ensureDecompiled()
    assert not f['post'].italicAngle and f['name'].getDebugName(5)=='Version 1.092'
    locations=list(product(WEIGHTS,(0,28),(7.5,15)))
    model=VariationModel([grid(f,p) for p in locations],axisOrder=['wght','TCUT','opsz'])
    names=f.getBestCmap()
    reverse=f.getReverseGlyphMap()
    table=f['GPOS'].table
    left=(names[ord('T')],)
    rows={};bases={}
    for group,amounts in GROUPS.items():
        key=tuple(names[ord(c)] for c in group)
        values=[-otRound(amounts[int(t==28)][WEIGHTS.index(w)]*(.68 if o==7.5 else 1))
                for w,t,o in locations]
        deltas=model.getDeltas(values,round=otRound)
        bases[key]=deltas[0]
        rows[key]={support_key(s):v for s,v in zip(model.supports[1:],deltas[1:]) if v}
    ids=append_rows(f,'GDEF',rows)
    mapping={(left,key):(otl.buildValue({'XAdvance':bases[key],
             'XAdvDevice':vb.buildVarDevTable(ids[key])}),None) for key in rows}
    pair=otl.buildPairPosClassesSubtable(mapping,reverse)
    # Retain all existing accent exceptions. Precomposed forms are outside
    # the classes. If a separate combining mark follows, skip the extra kern
    # so the original accent-specific adjustments in protect92 remain valid.
    marks=[n for n,k in f['GDEF'].table.GlyphClassDef.classDefs.items() if k==3]
    assert marks and names[0x301] in marks
    inputs=[left,tuple(n for group in rows for n in group)]
    lookups=table.LookupList.Lookup
    index=len(lookups)
    lookups.append(otl.buildLookup([pair]))
    lookups.append(otl.buildLookup([contextual(reverse,inputs,marks),contextual(reverse,inputs,[],index)]))
    table.LookupList.LookupCount=len(lookups)
    kern,=[r.Feature for r in table.FeatureList.FeatureRecord if r.FeatureTag=='kern']
    kern.LookupListIndex.append(index+1)
    kern.LookupCount=len(kern.LookupListIndex)
    protect(f,kern)
    f['head'].fontRevision=1.093
    for record in f['name'].names:
        s=record.toUnicode()
        if '1.092' in s:record.string=s.replace('1.092','1.093').encode(record.getEncoding())

def build(src=Path('Fonts'),dest=Path('Fonts')):
    dest=Path(dest)
    dest.mkdir(exist_ok=True,parents=True)
    path=Path(src)/'TynecutGrotesk-VF.ttf'
    with TTFont(path) as f:
        apply(f)
        save(f,dest/path.stem)
    print(path.name,'1.093',flush=True)

# One mark per key. Explicit, shaped T + base + top-mark triples only.
# Extra space for carons and other unusually close encoded combinations,
# plus non-precomposed combinations such as r + tilde. The arched T has
# its own angle response. Fit with the lower outline of the mark and the
# facing edge of the crossbar, allowing 240u nominal radial clearance.
# Each row supplies values at the four cuts. At each cut the first five
# values are display, then five for text. Both use ascending WEIGHTS.
CUTS=(0,14,21,28)
RELIEF={
    ('T','a\u030b'): (0, 0, 0, 88, 112, 0, 0, 0, 0, 0, 0, 0, 24, 216, 200, 0, 0, 0, 56, 72, 0, 0, 80, 288, 256, 0, 0, 0, 112, 120, 0, 0, 136, 360, 320, 0, 0, 0, 176, 184),
    ('T','a\u030c'): (80, 120, 152, 200, 184, 0, 32, 56, 64, 48, 8, 32, 48, 72, 24, 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    ('T','c\u0303'): (32, 120, 192, 288, 280, 0, 16, 80, 144, 144, 104, 208, 296, 400, 368, 0, 80, 168, 256, 224, 144, 248, 344, 464, 416, 16, 120, 208, 312, 272, 184, 296, 400, 536, 472, 40, 160, 256, 368, 328),
    ('T','c\u0304'): (0, 0, 0, 16, 40, 0, 0, 0, 0, 0, 0, 0, 48, 104, 104, 0, 0, 0, 0, 0, 0, 16, 96, 160, 144, 0, 0, 0, 24, 8, 0, 72, 160, 216, 184, 0, 0, 16, 80, 48),
    ('T','c\u0306'): (0, 0, 32, 160, 152, 0, 0, 0, 16, 16, 0, 0, 0, 48, 8, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    ('T','c\u0308'): (0, 0, 32, 144, 152, 0, 0, 0, 0, 16, 0, 16, 64, 128, 104, 0, 0, 0, 0, 0, 0, 56, 104, 144, 88, 0, 0, 0, 0, 0, 32, 104, 144, 160, 88, 0, 0, 48, 24, 0),
    ('T','c\u030b'): (0, 0, 0, 64, 88, 0, 0, 0, 0, 0, 0, 0, 0, 192, 176, 0, 0, 0, 32, 40, 0, 0, 40, 264, 232, 0, 0, 0, 88, 96, 0, 0, 104, 336, 296, 0, 0, 0, 144, 160),
    ('T','e\u030b'): (0, 0, 0, 72, 88, 0, 0, 0, 0, 0, 0, 0, 0, 192, 184, 0, 0, 0, 32, 48, 0, 0, 48, 264, 240, 0, 0, 0, 88, 96, 0, 0, 104, 336, 304, 0, 0, 0, 152, 160),
    ('T','o\u030c'): (152, 200, 240, 312, 296, 56, 104, 144, 176, 152, 80, 112, 144, 184, 136, 0, 24, 40, 48, 0, 48, 64, 88, 120, 48, 0, 0, 0, 0, 0, 0, 16, 24, 40, 0, 0, 0, 0, 0, 0),
    ('T','r\u0300'): (688, 688, 688, 600, 520, 448, 448, 448, 312, 232, 616, 608, 592, 472, 368, 376, 368, 344, 184, 80, 584, 560, 536, 408, 280, 344, 320, 288, 120, 0, 536, 504, 480, 328, 184, 296, 264, 232, 40, 0),
    ('T','r\u0302'): (1016, 1136, 1256, 1256, 1184, 728, 840, 936, 960, 896, 1096, 1224, 1360, 1376, 1280, 784, 904, 1016, 1072, 992, 1128, 1272, 1408, 1448, 1336, 816, 944, 1064, 1128, 1048, 1168, 1320, 1464, 1520, 1392, 848, 984, 1104, 1184, 1112),
    ('T','r\u0303'): (1296, 1328, 1352, 1272, 1192, 1040, 1080, 1096, 984, 904, 1368, 1416, 1456, 1384, 1272, 1096, 1144, 1176, 1088, 984, 1408, 1464, 1504, 1448, 1320, 1128, 1184, 1216, 1144, 1032, 1448, 1512, 1560, 1520, 1376, 1160, 1224, 1264, 1200, 1088),
    ('T','r\u0304'): (1096, 1096, 1104, 1000, 952, 856, 856, 856, 712, 664, 1168, 1184, 1208, 1088, 1016, 920, 928, 944, 800, 728, 1208, 1232, 1256, 1144, 1048, 944, 968, 984, 856, 768, 1248, 1280, 1320, 1200, 1096, 976, 1008, 1024, 912, 808),
    ('T','r\u0306'): (1200, 1200, 1192, 1144, 1064, 960, 960, 944, 856, 776, 1160, 1136, 1120, 1032, 912, 928, 904, 872, 744, 624, 1176, 1144, 1112, 1000, 864, 944, 904, 864, 712, 576, 1216, 1168, 1128, 984, 832, 968, 928, 880, 704, 544),
    ('T','r\u0308'): (1144, 1168, 1192, 1128, 1064, 904, 928, 944, 840, 776, 1216, 1224, 1224, 1112, 1008, 968, 984, 984, 832, 720, 1256, 1272, 1264, 1128, 1000, 992, 1024, 1016, 840, 712, 1296, 1320, 1304, 1144, 1000, 1024, 1064, 1056, 864, 712),
    ('T','r\u030a'): (720, 704, 688, 560, 440, 480, 464, 440, 272, 152, 784, 744, 712, 544, 384, 536, 512, 464, 256, 96, 824, 792, 744, 560, 384, 568, 544, 504, 272, 96, 864, 840, 800, 584, 392, 600, 584, 544, 296, 104),
    ('T','r\u030b'): (896, 976, 1048, 1048, 992, 632, 704, 768, 760, 704, 976, 1064, 1152, 1176, 1088, 696, 776, 848, 864, 800, 1008, 1104, 1200, 1248, 1144, 720, 808, 888, 920, 856, 1048, 1152, 1264, 1320, 1208, 752, 848, 936, 984, 920),
    ('T','s\u0303'): (296, 368, 432, 504, 496, 176, 256, 312, 352, 352, 368, 456, 536, 616, 584, 240, 328, 400, 464, 432, 408, 504, 584, 680, 632, 272, 360, 440, 520, 480, 448, 552, 640, 752, 688, 296, 400, 488, 576, 536),
    ('T','s\u0304'): (96, 136, 184, 232, 256, 0, 40, 80, 80, 112, 168, 224, 288, 320, 320, 56, 112, 160, 176, 176, 208, 272, 336, 376, 360, 88, 144, 200, 232, 216, 248, 320, 400, 432, 400, 120, 184, 248, 288, 256),
    ('T','s\u0306'): (200, 240, 272, 376, 368, 96, 136, 168, 224, 224, 160, 176, 200, 264, 224, 64, 80, 96, 112, 72, 176, 184, 192, 232, 168, 80, 88, 88, 80, 24, 216, 208, 208, 216, 136, 112, 112, 96, 72, 0),
    ('T','s\u0308'): (144, 208, 272, 360, 368, 48, 104, 168, 208, 224, 216, 264, 304, 344, 320, 104, 168, 200, 200, 168, 256, 312, 344, 360, 304, 136, 200, 232, 208, 160, 296, 360, 384, 376, 304, 168, 240, 280, 232, 160),
    ('T','s\u030b'): (0, 16, 128, 280, 304, 0, 0, 0, 136, 152, 0, 104, 232, 408, 392, 0, 0, 64, 240, 248, 8, 144, 280, 480, 448, 0, 0, 112, 296, 304, 48, 192, 344, 552, 512, 0, 24, 152, 352, 368),
    ('T','u\u030c'): (64, 56, 48, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    ('T','v\u0302'): (0, 0, 24, 16, 0, 0, 0, 0, 0, 0, 0, 0, 128, 144, 48, 0, 0, 0, 0, 0, 0, 40, 184, 208, 104, 0, 0, 0, 24, 0, 0, 88, 240, 288, 160, 0, 0, 8, 80, 8),
    ('T','v\u0304'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0, 0, 0, 0, 0, 16, 56, 88, 0, 0, 0, 0, 0, 0, 0),
    ('T','v\u0308'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 40, 32, 0, 0, 0, 0, 0, 0, 0, 64, 88, 80, 0, 0, 0, 0, 0, 0, 0),
    ('T','v\u030b'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 32, 80, 0, 0, 0, 0, 0, 0),
    ('T','v\u030c'): (64, 56, 48, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    ('T','y\u0306'): (168, 168, 160, 104, 24, 56, 56, 48, 0, 0, 128, 104, 88, 0, 0, 24, 0, 0, 0, 0, 144, 112, 80, 0, 0, 40, 8, 0, 0, 0, 184, 136, 96, 0, 0, 72, 32, 0, 0, 0),
    ('T','y\u030b'): (0, 0, 16, 8, 0, 0, 0, 0, 0, 0, 0, 32, 120, 136, 48, 0, 0, 0, 0, 0, 0, 72, 168, 208, 104, 0, 0, 0, 16, 0, 16, 120, 232, 280, 168, 0, 0, 32, 72, 16),
    ('T','y\u030c'): (264, 256, 240, 120, 32, 152, 144, 128, 0, 0, 192, 168, 144, 0, 0, 88, 64, 24, 0, 0, 160, 120, 88, 0, 0, 48, 16, 0, 0, 0, 112, 72, 24, 0, 0, 8, 0, 0, 0, 0),
    ('T.bridge','a\u030b'): (0, 0, 0, 8, 32, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 0, 0, 0, 0, 0, 0, 0, 0, 8, 56, 0, 0, 0, 0, 0, 0, 0, 0, 144, 216, 0, 0, 0, 8, 80),
    ('T.bridge','a\u030c'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0, 0, 0, 0, 0, 0, 96, 168, 0, 0, 0, 0, 32),
    ('T.bridge','c\u0303'): (8, 64, 120, 208, 200, 0, 0, 16, 64, 64, 0, 56, 128, 256, 280, 0, 0, 32, 112, 144, 8, 96, 184, 328, 376, 0, 8, 88, 192, 232, 136, 240, 336, 496, 560, 48, 144, 232, 352, 416),
    ('T.bridge','c\u0304'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 128, 0, 0, 0, 0, 0, 0, 0, 16, 136, 208, 0, 0, 0, 0, 72, 0, 72, 160, 288, 384, 0, 0, 56, 152, 240),
    ('T.bridge','c\u0306'): (0, 0, 0, 8, 8, 0, 0, 0, 0, 0, 0, 0, 0, 128, 152, 0, 0, 0, 0, 16, 0, 0, 24, 184, 224, 0, 0, 0, 40, 88, 0, 72, 144, 320, 384, 0, 0, 48, 184, 240),
    ('T.bridge','c\u0308'): (0, 0, 0, 64, 72, 0, 0, 0, 0, 0, 0, 0, 48, 192, 240, 0, 0, 0, 56, 96, 0, 0, 104, 264, 320, 0, 0, 8, 120, 184, 24, 136, 240, 416, 488, 0, 40, 144, 272, 352),
    ('T.bridge','c\u030b'): (0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 32, 0, 0, 0, 0, 0, 0, 0, 0, 120, 192, 0, 0, 0, 0, 48),
    ('T.bridge','e\u030b'): (0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 0, 0, 0, 0, 0, 0, 0, 0, 120, 192, 0, 0, 0, 0, 56),
    ('T.bridge','o\u030c'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 80, 0, 0, 0, 0, 0, 0, 0, 0, 80, 144, 0, 0, 0, 0, 0, 0, 0, 56, 208, 280, 0, 0, 0, 64, 144),
    ('T.bridge','r\u0300'): (56, 0, 0, 0, 0, 0, 0, 0, 0, 0, 112, 128, 144, 16, 0, 0, 0, 0, 0, 0, 136, 160, 184, 144, 120, 0, 0, 0, 0, 0, 576, 608, 640, 608, 608, 336, 368, 392, 320, 320),
    ('T.bridge','r\u0302'): (896, 792, 696, 488, 416, 656, 552, 448, 200, 128, 832, 848, 872, 744, 656, 592, 608, 624, 456, 368, 808, 840, 864, 832, 800, 568, 600, 616, 544, 512, 1208, 1248, 1288, 1272, 1248, 968, 1008, 1040, 984, 960),
    ('T.bridge','r\u0303'): (936, 832, 728, 504, 424, 696, 592, 480, 216, 136, 912, 928, 952, 824, 736, 672, 688, 712, 536, 448, 936, 976, 1008, 976, 944, 696, 736, 760, 688, 656, 1400, 1448, 1496, 1480, 1464, 1160, 1208, 1248, 1192, 1176),
    ('T.bridge','r\u0304'): (680, 576, 472, 232, 184, 440, 336, 224, 0, 0, 752, 768, 792, 632, 576, 512, 528, 544, 344, 288, 792, 816, 840, 784, 784, 552, 576, 600, 496, 496, 1248, 1280, 1320, 1272, 1288, 1008, 1040, 1072, 984, 1000),
    ('T.bridge','r\u0306'): (720, 608, 496, 304, 224, 480, 368, 248, 16, 0, 784, 792, 800, 696, 608, 544, 552, 552, 408, 320, 816, 832, 848, 832, 800, 576, 592, 600, 544, 512, 1264, 1288, 1304, 1304, 1288, 1024, 1048, 1064, 1016, 1000),
    ('T.bridge','r\u0308'): (728, 640, 560, 360, 296, 488, 400, 312, 72, 8, 792, 832, 872, 760, 688, 552, 592, 632, 472, 400, 832, 880, 928, 912, 896, 592, 640, 680, 624, 608, 1288, 1344, 1400, 1400, 1400, 1048, 1104, 1160, 1112, 1112),
    ('T.bridge','r\u030a'): (304, 176, 56, 0, 0, 64, 0, 0, 0, 0, 376, 376, 376, 192, 64, 136, 136, 128, 0, 0, 416, 416, 424, 344, 264, 176, 176, 176, 56, 0, 872, 880, 896, 824, 768, 632, 640, 648, 536, 480),
    ('T.bridge','r\u030b'): (656, 560, 472, 280, 224, 416, 320, 224, 0, 0, 592, 616, 648, 544, 472, 352, 376, 400, 256, 176, 568, 608, 640, 632, 608, 328, 368, 400, 344, 320, 992, 1040, 1088, 1104, 1096, 752, 800, 848, 816, 808),
    ('T.bridge','s\u0303'): (272, 312, 360, 424, 344, 168, 216, 248, 272, 200, 248, 304, 368, 472, 496, 152, 208, 264, 320, 352, 272, 352, 424, 544, 592, 176, 248, 320, 400, 440, 400, 488, 576, 712, 776, 304, 392, 464, 560, 624),
    ('T.bridge','s\u0304'): (16, 56, 104, 152, 104, 0, 0, 0, 0, 0, 88, 144, 208, 280, 344, 0, 48, 96, 136, 192, 128, 192, 256, 352, 424, 24, 88, 152, 200, 280, 248, 320, 400, 504, 600, 144, 224, 288, 360, 448),
    ('T.bridge','s\u0306'): (56, 96, 128, 224, 152, 0, 0, 24, 80, 0, 120, 168, 216, 344, 368, 24, 64, 112, 192, 224, 152, 208, 264, 400, 440, 56, 104, 152, 248, 296, 264, 328, 384, 536, 600, 168, 224, 280, 392, 448),
    ('T.bridge','s\u0308'): (64, 128, 192, 280, 216, 0, 24, 88, 128, 72, 128, 208, 288, 408, 456, 24, 104, 184, 264, 304, 168, 256, 344, 480, 536, 64, 152, 240, 328, 392, 288, 384, 480, 632, 704, 192, 288, 376, 480, 560),
    ('T.bridge','s\u030a'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 56, 80, 0, 0, 0, 0, 0),
    ('T.bridge','s\u030b'): (0, 48, 104, 200, 152, 0, 0, 0, 56, 0, 0, 0, 64, 192, 232, 0, 0, 0, 40, 80, 0, 0, 56, 200, 248, 0, 0, 0, 48, 104, 0, 80, 168, 336, 408, 0, 0, 64, 184, 256),
    ('T.bridge','v\u0304'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 16, 56, 88, 40, 56, 0, 0, 0, 0, 0),
    ('T.bridge','v\u0306'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 40, 56, 80, 72, 56, 0, 0, 0, 0, 0),
    ('T.bridge','v\u0308'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 64, 120, 176, 160, 168, 0, 8, 64, 8, 8),
    ('T.bridge','y\u0306'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 232, 256, 272, 264, 256, 128, 144, 160, 112, 96),
    ('T.bridge','y\u030b'): (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8, 56, 64, 64, 0, 0, 0, 0, 0),
}

def protect(f,kern):
    table=f['GPOS'].table
    lookups=table.LookupList.Lookup
    reverse=f.getReverseGlyphMap()
    names=f.getBestCmap()
    points=[grid(f,(w,t,o)) for t,o,w in product(CUTS,(15,7.5),WEIGHTS)]
    model=VariationModel(points,axisOrder=['wght','TCUT','opsz'])
    bases={};rows={}
    for key,vals in RELIEF.items():
        deltas=model.getDeltas(vals,round=otRound)
        bases[key]=deltas[0]
        rows[key]={support_key(s):v for s,v in zip(model.supports[1:],deltas[1:]) if v}
    ids=append_rows(f,'GDEF',rows)
    contexts=[]
    for key in rows:
        t,seq=key
        cap=names[ord('T')]+t[1:]
        value=otl.buildValue({'XAdvance':bases[key],'XAdvDevice':vb.buildVarDevTable(ids[key])})
        index=len(lookups)
        lookups.append(otl.buildLookup(otl.buildSinglePos({cap:value},reverse)))
        ctx=contextual(reverse,[(cap,)],[],index)
        ctx.LookAheadCoverage=[otl.buildCoverage([names[ord(c)]],reverse) for c in seq]
        ctx.LookAheadGlyphCount=2
        contexts.append(ctx)
    kern.LookupListIndex.append(len(lookups))
    lookups.append(otl.buildLookup(contexts))
    table.LookupList.LookupCount=len(lookups)
    kern.LookupCount=len(kern.LookupListIndex)

if __name__=='__main__':build()
