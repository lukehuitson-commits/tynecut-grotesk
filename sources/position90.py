"""Extend base anchors and pair positioning without changing existing pairs."""
from collections import defaultdict
from copy import deepcopy
from math import radians, tan
from unicodedata import normalize
from fontTools.misc.roundTools import otRound
from fontTools.varLib.builder import buildVarDevTable
from family90 import append_rows, data_row

LEFT = {'Ð':'D','ð':'o','Þ':'P','þ':'p','Đ':'D','đ':'d','Ħ':'H','ħ':'h'}
RIGHT = dict(LEFT, **{'ð':'b', 'þ':'b'})

def _offsets(f, names):
    # D and h are translated by the full new bearing. H gains half on
    # each side. Keep the anchors on the original body at all locations.
    advances = f['HVAR'].table.AdvWidthMap.mapping
    rows, dx = {}, {}
    for c, divisor in [('Ð',1),('Đ',1),('Ħ',2),('ħ',1)]:
        n, origin = names[c], names[LEFT[c]]
        dx[n] = otRound((f['hmtx'][n][0]-f['hmtx'][origin][0])/divisor)
        newer = data_row(f, 'HVAR', advances[n])
        older = data_row(f, 'HVAR', advances[origin])
        rows[n] = {k:otRound((newer[k]-older[k])/divisor) for k in newer.keys() | older.keys()}
    return dx, append_rows(f, 'GDEF', rows)

def _marks(f, sub, names, offsets, ids):
    records = dict(zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord))
    lean = tan(radians(-f['post'].italicAngle))
    for c, src in LEFT.items():
        n, origin = names[c], names[src]
        if origin not in records:
            continue
        base = deepcopy(records[origin])
        for a in base.BaseAnchor:
            if a is None:
                continue
            if n in offsets:
                assert a.Format == 1
                a.XCoordinate += offsets[n]
                a.Format = 3
                a.XDeviceTable = buildVarDevTable(ids[n])
                a.YDeviceTable = None
            # Retain p's variable horizontal offset and its low descender
            # anchors. Raise only the top accent to clear the ascender.
            if c in 'ðþÞ' and a.YCoordinate > 4000:
                height = f['glyf'][n].yMax + 455
                a.XCoordinate += otRound(lean*(height-a.YCoordinate))
                a.YCoordinate = height
        records[n] = base
    sub.BaseCoverage.glyphs = sorted(records, key=f.getGlyphID)
    sub.BaseArray.BaseRecord = [records[n] for n in sub.BaseCoverage.glyphs]
    sub.BaseArray.BaseCount = len(records)

def _pairs(f, sub, left, right, skip):
    if sub.Format == 2:
        covered = set(sub.Coverage.glyphs)
        for first, new in left.items():
            if first in covered:
                covered.update(new)
        sub.Coverage.glyphs = sorted(covered, key=f.getGlyphID)
        for classes, alts in ((sub.ClassDef1.classDefs, left), (sub.ClassDef2.classDefs, right)):
            for parent, extra in alts.items():
                if parent in classes:
                    classes.update(dict.fromkeys(extra, classes[parent]))
        return
    assert sub.Format == 1
    rows = dict(zip(sub.Coverage.glyphs, sub.PairSet))
    for first, row in list(rows.items()):
        # Expand right occurrences before duplicating rows so intersections
        # of two added letters inherit the same variable device values.
        more = []
        for pair in row.PairValueRecord:
            for name in right.get(pair.SecondGlyph, ()):
                other = deepcopy(pair)
                other.SecondGlyph = name
                more.append(other)
        if more:
            row.PairValueRecord.extend(more)
            row.PairValueRecord.sort(key=lambda p:f.getGlyphID(p.SecondGlyph))
            row.PairValueCount = len(row.PairValueRecord)
        for name in left.get(first, ()):
            new = deepcopy(row)
            new.PairValueRecord = [p for p in new.PairValueRecord if (name, p.SecondGlyph) not in skip]
            new.PairValueCount = len(new.PairValueRecord)
            if new.PairValueCount:
                rows[name] = new
    sub.Coverage.glyphs = sorted(rows, key=f.getGlyphID)
    sub.PairSet = [rows[n] for n in sub.Coverage.glyphs]
    sub.PairSetCount = len(rows)

def apply(f):
    names = {chr(cp):n for cp,n in f.getBestCmap().items()}
    left, right = defaultdict(list), defaultdict(list)
    classes = f['GDEF'].table.GlyphClassDef.classDefs
    for c, parent in LEFT.items():
        n = names[c]
        assert n not in classes
        if names[parent] in classes:
            classes[n] = classes[names[parent]]
        left[names[parent]].append(n)
        right[names[RIGHT[c]]].append(n)
    # The swept ascender and lowered bowl need clearance in Black.
    skip = {(names[c],n) for c,after in [('ð','Y'),('Þ','J')]
            for ch,n in names.items() if normalize('NFD',ch)[0] == after}
    offsets, ids = _offsets(f,names)
    for lookup in f['GPOS'].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            if lookup.LookupType == 4:
                _marks(f, sub, names, offsets, ids)
            elif lookup.LookupType == 2:
                _pairs(f, sub, left, right, skip)
            else:
                raise ValueError(('Unexpected positioning', lookup.LookupType))
