"""Write Tynecut's substitutions and non-pair positioning as UFO features.

The ordinary pairs live in kerning.plist, mark positioning in glyph anchors.
Only the remaining context-dependent adjustments belong in the kern block.
"""
from fontTools.misc.roundTools import otRound
from fontTools.varLib.varStore import VarStoreInstancer


def _group(name, glyphs):
    rows = ['    ' + ' '.join(glyphs[i:i + 8]) for i in range(0, len(glyphs), 8)]
    return [f'@{name} = [', *rows, '];', '']


def _coverage(coverage):
    names = coverage.glyphs
    return names[0] if len(names) == 1 else '[' + ' '.join(names) + ']'


def _lookup(table, index):
    return [getattr(sub, 'ExtSubTable', sub)
            for sub in table.LookupList.Lookup[index].SubTable]


def _composition(table, indices):
    # Use two passes so the second rule sees dotless letters made by the first.
    remove_dot, narrow_marks, compose = indices
    body = []
    for index, name in ((remove_dot, 'Dotless'), (narrow_marks, 'NarrowMarks')):
        rule, = _lookup(table, index)
        action, = rule.SubstLookupRecord
        helper, = _lookup(table, action.LookupListIndex)
        assert rule.Format == 3 and action.SequenceIndex == 0
        yield f'lookup {name} {{'
        for src, dst in helper.mapping.items():
            target = dst if isinstance(dst, str) else ' '.join(dst)
            yield f'    sub {src} by {target};'
        yield f'}} {name};'
        yield ''
        current, = rule.InputCoverage
        parts = [_coverage(x) for x in reversed(rule.BacktrackCoverage)]
        parts.append(f"{_coverage(current)}' lookup {name}")
        parts.extend(_coverage(x) for x in rule.LookAheadCoverage)
        body.extend([f'    lookup Apply{name} {{',
                     '        lookupflag UseMarkFilteringSet @TopMarks;',
                     '        sub ' + ' '.join(parts) + ';',
                     f'    }} Apply{name};'])

    yield 'feature ccmp {'
    yield from body
    yield '    lookupflag UseMarkFilteringSet @TopMarks;'
    ligatures, = _lookup(table, compose)
    for base, rules in ligatures.ligatures.items():
        for rule in rules:
            source = ' '.join([base, *rule.Component])
            yield f'    sub {source} by {rule.LigGlyph};'
    yield '} ccmp;'
    yield ''


def _substitutions(font):
    table = font['GSUB'].table
    # Preserve lookup order, especially sups before tnum when both are on.
    for record in sorted(table.FeatureList.FeatureRecord,
                         key=lambda r: r.Feature.LookupListIndex[0]):
        tag = record.FeatureTag
        indices = record.Feature.LookupListIndex
        if tag == 'ccmp':
            yield from _composition(table, indices)
            continue
        yield f'feature {tag} {{'
        params = record.Feature.FeatureParams
        if params:
            name = font['name'].getDebugName(params.UINameID)
            yield f'    featureNames {{ name "{name}"; }};'
        for index in indices:
            for sub in _lookup(table, index):
                for glyph, alternate in sub.mapping.items():
                    yield f'    sub {glyph} by {alternate};'
        yield f'}} {tag};'
        yield ''


def _advance(value, store):
    delta = 0
    device = getattr(value, 'XAdvDevice', None)
    if device:
        assert device.DeltaFormat == 0x8000
        delta = store[(device.StartSize << 16) | device.EndSize]
    return otRound(value.XAdvance + delta)


def _contexts(table, indices, store):
    for index in indices:
        rules = _lookup(table, index)
        if rules[0].LookupType != 8:
            continue
        yield f'    lookup AccentSpacing{index} {{'
        for rule in rules:
            assert rule.Format == 3 and not rule.BacktrackCoverage
            if not rule.PosLookupRecord:
                # In the upright, the original T pair lookup skips lower-case
                # letters with a following mark. Undo that pair only in this
                # context since the UFO pair table includes it unconditionally.
                left, rights = rule.InputCoverage
                marks, = rule.LookAheadCoverage
                action, = rules[1].PosLookupRecord
                pair, = _lookup(table, action.LookupListIndex)
                row = pair.Class1Record[pair.ClassDef1.classDefs.get(left.glyphs[0], 0)]
                for right in rights.glyphs:
                    cell = row.Class2Record[pair.ClassDef2.classDefs[right]]
                    amount = -_advance(cell.Value1, store)
                    yield f"        pos {_coverage(left)}' {amount} {right} {_coverage(marks)};"
            elif len(rule.LookAheadCoverage) == 2:
                # Two-glyph cases, including precomposed letters, are already
                # in kerning.plist. Keep the three-glyph accent exceptions here.
                left, = rule.InputCoverage
                right, mark = rule.LookAheadCoverage
                action, = rule.PosLookupRecord
                single, = _lookup(table, action.LookupListIndex)
                amount = _advance(single.Value, store)
                yield f"        pos {_coverage(left)}' {amount} {_coverage(right)} {_coverage(mark)};"
        yield f'    }} AccentSpacing{index};'


def features(font, location=None):
    """Return features.fea at normalized, post-avar coordinates for this UFO."""
    gdef = font['GDEF'].table
    classes = gdef.GlyphClassDef.classDefs
    lines = ['languagesystem DFLT dflt;', '']
    for kind, name in ((1, 'BaseGlyphs'), (3, 'CombiningMarks')):
        lines.extend(_group(name, [g for g, c in classes.items() if c == kind]))
    lines.extend(_group('TopMarks', gdef.MarkGlyphSetsDef.Coverage[0].glyphs))
    lines.extend(['table GDEF {', '    GlyphClassDef @BaseGlyphs, , @CombiningMarks, ;',
                  '} GDEF;', ''])
    lines.extend(_substitutions(font))
    table = font['GPOS'].table
    records = {r.FeatureTag: r.Feature.LookupListIndex for r in table.FeatureList.FeatureRecord}
    index, = records['cpsp']
    spacing, = _lookup(table, index)
    assert spacing.Format == 1 and spacing.ValueFormat == 5
    lines.extend(_group('Capitals', spacing.Coverage.glyphs))
    lines.extend(['feature cpsp {',
                  f'    pos @Capitals <{spacing.Value.XPlacement} 0 {spacing.Value.XAdvance} 0>;',
                  '} cpsp;', ''])
    store = VarStoreInstancer(gdef.VarStore, font['fvar'].axes, location or {})
    lines.extend(['feature kern {', '    # Automatic Code'])
    lines.extend(_contexts(table, records['kern'], store))
    lines.extend(['} kern;', ''])
    return '\n'.join(lines)
