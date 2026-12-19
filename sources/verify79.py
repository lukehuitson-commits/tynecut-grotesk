"""Study 79. Run with fontTools and Brotli in the folder containing Fonts.
Test the compiled desktop and web faces without a reference build.
"""
from collections import defaultdict
from itertools import product
from pathlib import Path

from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont


def require(condition, *description):
    if not condition:
        raise ValueError(' '.join(map(str, description)))


def parity(font, web):
    # WOFF2 can encode outlines, horizontal metrics and offsets differently.
    require(font.flavor is None and web.flavor == 'woff2', 'wrong containers')
    require(set(font.keys()) == set(web.keys()), 'table inventory differs')
    for tag in font.reader.keys():
        if tag not in {'head', 'glyf', 'loca', 'hmtx'}:
            require(font.getTableData(tag) == web.getTableData(tag), 'web table differs', tag)
    for attr in ('unitsPerEm', 'fontRevision', 'macStyle', 'xMin', 'xMax', 'yMin', 'yMax'):
        require(getattr(font['head'], attr) == getattr(web['head'], attr), 'web header', attr)
    require(font.getGlyphOrder() == web.getGlyphOrder(), 'web glyph order')
    require(font['hmtx'].metrics == web['hmtx'].metrics, 'web metrics')
    for name in font.getGlyphOrder():
        a, b = font['glyf'][name], web['glyf'][name]
        require(a.numberOfContours == b.numberOfContours, name, 'web contours')
        if a.isComposite():
            require(a.components == b.components, name, 'web components')
        elif a.numberOfContours:
            require((a.coordinates, a.endPtsOfContours, a.flags) ==
                    (b.coordinates, b.endPtsOfContours, b.flags), name, 'web outline')


def features(f, digits):
    table = f['GSUB'].table
    records = table.FeatureList.FeatureRecord
    tags = [rec.FeatureTag for rec in records]
    require({'tnum', 'sups', 'ss07', 'ss14', 'ss15', 'ss16', 'ss19'} <= set(tags),
            'missing substitution feature', tags)
    for record in table.ScriptList.ScriptRecord:
        script = record.Script
        for lang in [script.DefaultLangSys] + [item.LangSys for item in script.LangSysRecord]:
            if lang:
                require(tags.index('tnum') in lang.FeatureIndex and
                        tags.index('tnum') != lang.ReqFeatureIndex,
                        record.ScriptTag, 'tnum must be optional and available')

    def single(tag):
        lookup_ids = records[tags.index(tag)].Feature.LookupListIndex
        require(len(lookup_ids) == 1, tag, 'expected a single lookup')
        lookup = table.LookupList.Lookup[lookup_ids[0]]
        require(lookup.LookupType == 1, tag, 'expected single substitution')
        return lookup_ids[0], {a:b for sub in lookup.SubTable for a,b in sub.mapping.items()}

    first, sups = single('sups')
    last, tab = single('tnum')
    require(first < last and [sups[n] for n in digits] ==
            [f.getBestCmap()[ord(c)] for c in '⁰¹²³⁴⁵⁶⁷⁸⁹'], 'superscript precedence')
    targets = set(tab.values())
    require(set(tab) == set(digits) and len(targets) == 10, 'tnum must map all ten digits only')
    require(targets.isdisjoint(f.getBestCmap().values()), 'encoded tabular alternate')
    pos = f['GPOS'].table
    layout = {r.FeatureTag:r.Feature.LookupListIndex for r in pos.FeatureList.FeatureRecord}
    require(layout.get('kern') and layout.get('mark'), 'missing GPOS features')
    # A beam I needs extra room after 4. Bridge uses this I by default,
    # while Grotesk exposes it through ss14. Preserve the exact original
    # variable adjustments and reject any other kern involving tnum.
    _, i_forms = single('ss14')
    cap_i = {f.getBestCmap()[ord(c)] for c in 'IÌÍÎÏĨĪĬĮİ'}
    beams = cap_i if 'Bridge' in f['name'].getDebugName(1) else {i_forms[n] for n in cap_i}
    seen = set()
    for index in layout['kern']:
        lookup = pos.LookupList.Lookup[index]
        if lookup.LookupType == 8:
            # Contextual T clearance may address neither tabular glyphs nor
            # unrelated targets. Only the capital receives an advance change.
            for sub in lookup.SubTable:
                # Study 93 restricts the upright T pair lookup to unmarked
                # lowercase. Validate the ignored mark and active cases.
                if sub.Format==3 and len(sub.InputCoverage)==2:
                    names=f.getBestCmap()
                    lhs=[names[ord('T')]]
                    rhs={names[ord(c)] for c in 'aceosuyrwv'}
                    require(not sub.BacktrackCoverage and sub.InputCoverage[0].glyphs==lhs and
                            set(sub.InputCoverage[1].glyphs)==rhs and targets.isdisjoint(rhs),
                            'unexpected T pair class')
                    if sub.LookAheadCoverage:
                        marks={g for g,k in f['GDEF'].table.GlyphClassDef.classDefs.items() if k==3}
                        require(len(sub.LookAheadCoverage)==1 and set(sub.LookAheadCoverage[0].glyphs)==marks
                                and targets.isdisjoint(marks) and not sub.PosLookupRecord,'T mark exception')
                    else:
                        require(len(sub.PosLookupRecord)==1,'T pair action')
                        rec=sub.PosLookupRecord[0]
                        inner=pos.LookupList.Lookup[rec.LookupListIndex]
                        require(rec.SequenceIndex==0 and inner.LookupType==2,'T pair action type')
                        for st in inner.SubTable:
                            require(st.Format==2 and st.Coverage.glyphs==lhs and set(st.ClassDef2.classDefs)==rhs
                                    and not st.ValueFormat2 and all(row.Class2Record[0].Value1 is None or
                                    not any(vars(row.Class2Record[0].Value1).values()) for row in st.Class1Record),
                                    'T pair action targets')
                    continue
                require(sub.Format == 3 and len(sub.InputCoverage)==1 and
                        len(sub.LookAheadCoverage)==2, 'unexpected context')
                require(all(targets.isdisjoint(c.glyphs) for c in
                            sub.BacktrackCoverage+sub.InputCoverage+sub.LookAheadCoverage),
                        'tabular glyph in mark clearance')
                for record in sub.PosLookupRecord:
                    inner = pos.LookupList.Lookup[record.LookupListIndex]
                    require(record.SequenceIndex==0 and inner.LookupType==1 and
                            all(set(st.Coverage.glyphs)==set(sub.InputCoverage[0].glyphs)
                                for st in inner.SubTable),'context target')
            continue
        require(lookup.LookupType == 2, 'unexpected kern lookup type')
        for sub in lookup.SubTable:
            if sub.Format == 2:
                require(targets.isdisjoint(sub.Coverage.glyphs) and
                        targets.isdisjoint(sub.ClassDef2.classDefs), 'tabular alternate in kerning class')
                require(all(rec is None or not any(vars(rec).values()) for row in sub.Class1Record
                            for rec in (row.Class2Record[0].Value1,row.Class2Record[0].Value2)), 'nonempty default right class')
                continue
            require(sub.Format == 1, 'unexpected pair format')
            rows = dict(zip(sub.Coverage.glyphs, sub.PairSet))
            require(all(rec.SecondGlyph not in targets for row in sub.PairSet
                        for rec in row.PairValueRecord), 'tabular alternate on the right')
            for left in targets.intersection(rows):
                require(left == tab[digits[4]] and digits[4] in rows, left, 'unexpected tnum pair')
                original = {rec.SecondGlyph:rec for rec in rows[digits[4]].PairValueRecord}
                for rec in rows[left].PairValueRecord:
                    right = rec.SecondGlyph
                    require(right in beams and right not in seen and rec == original.get(right),
                            left, right, 'unrecognised or altered 4/I adjustment')
                    seen.add(right)
    require(seen == beams, 'missing beam I adjustment', beams - seen)
    return tab


def hvar_width(f, name):
    hvar = f['HVAR'].table
    axes = [axis.axisTag for axis in f['fvar'].axes]
    index = hvar.AdvWidthMap.mapping[name]
    data = hvar.VarStore.VarData[index >> 16]
    widths = defaultdict(int)
    for k, value in zip(data.VarRegionIndex, data.Item[index & 65535]):
        region = hvar.VarStore.VarRegionList.Region[k].VarRegionAxis
        support = tuple(sorted((tag, (a.StartCoord, a.PeakCoord, a.EndCoord))
                               for tag,a in zip(axes, region) if a.PeakCoord))
        widths[support] += value
    return {region:amount for region,amount in widths.items() if amount}


def gvar_data(f, name):
    # Collect repeated support regions, including extra centring tuples.
    # The first two phantom points control bearings and horizontal advance.
    ink, widths = {}, defaultdict(int)
    count = len(f['glyf'][name].coordinates)
    for var in f['gvar'].variations[name]:
        key = tuple(sorted(var.axes.items()))
        points = var.coordinates
        require(len(points) == count+4 and None not in points, name, 'incomplete deltas')
        if key not in ink:
            ink[key] = [(0, 0)] * count
        ink[key] = [(x+dx,y+dy) for (x,y),(dx,dy) in zip(ink[key],points[:-4])]
        require(points[-4] == (0,0) and points[-3][1] == 0, name, 'phantom origin')
        widths[key] += points[-3][0] - points[-4][0]
    widths = {region:amount for region,amount in widths.items() if amount}
    require(widths == hvar_width(f, name), name, 'HVAR and phantom advances diverge')
    return ink, widths


def translation(a, b, amount, name):
    require(len(a)==len(b) and all(x+amount == u and y == v
            for (x,y),(u,v) in zip(a,b)), name, 'non-rigid or misplaced outline')


def figures(f, italic, version='1.079'):
    require(f['name'].getDebugName(5) == 'Version '+version and
            abs(f['head'].fontRevision - float(version)) < 1/65536, 'version')
    require(bool(f['head'].macStyle & 2) == italic, 'italic style flag')
    digits = [f.getBestCmap()[ord(c)] for c in '0123456789']
    alternates = features(f,digits)
    metrics = f['hmtx'].metrics
    require(len({metrics[d][0] for d in digits}) > 1, 'default figures must be proportional')
    cell = metrics[digits[4]][0] + 8
    cell_deltas = hvar_width(f, digits[4])
    for j, src in enumerate(digits):
        dst = alternates[src]
        a, b = f['glyf'][src], f['glyf'][dst]
        require(a.numberOfContours > 0 and a.endPtsOfContours == b.endPtsOfContours and
                a.flags == b.flags, dst, 'point topology')
        require(metrics[src][1] == a.xMin and metrics[dst] == (cell,b.xMin),
                dst, 'default horizontal metrics')
        shift = otRound((cell - metrics[src][0])/2)
        if j == 1:
            shift -= (51 if italic else 44)*8
        translation(a.coordinates, b.coordinates, shift, dst)
        source, sw = gvar_data(f, src)
        target, tw = gvar_data(f, dst)
        require(tw == cell_deltas, dst, 'variable cell width')
        # Compare coefficients for every variation support, not just masters.
        zero = [(0,0)] * len(a.coordinates)
        for key in source.keys() | target.keys() | sw.keys() | tw.keys():
            dx = otRound((tw.get(key,0) - sw.get(key,0))/2)
            translation(source.get(key,zero), target.get(key,zero), dx, dst)


if __name__ == '__main__':
    for family, italic in product(('Grotesk', 'Bridge'), (False, True)):
        stem = 'Tynecut' + family + ('-Italic' if italic else '') + '-VF'
        base = Path('Fonts') / stem
        with TTFont(base.with_suffix('.ttf')) as font, TTFont(base.with_suffix('.woff2')) as web:
            parity(font, web)
            figures(font, italic)
            figures(web, italic)
        print(stem, 'passed TTF and WOFF2 checks for features, outlines, HVAR and phantom widths')
