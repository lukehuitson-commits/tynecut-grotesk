"""Recover Tynecut's pair spacing and attachment anchors at a design location.

The two-letter cases of contextual lookups belong in kerning.plist. Rules
that inspect a third glyph (including exceptions before combining marks)
are exported separately in features.fea. Both use post-avar coordinates.
"""
from collections import defaultdict
from itertools import product

from fontTools.misc.roundTools import otRound
from fontTools.varLib.varStore import VarStoreInstancer


def _tables(lookup):
    for table in lookup.SubTable:
        yield getattr(table, 'ExtSubTable', table)


def _var(device):
    if device is None:
        return None
    if device.DeltaFormat != 0x8000:
        raise ValueError("Unexpected pixel device in variable positioning")
    return (device.StartSize << 16) | device.EndSize


def _kern(value):
    return value.XAdvance, _var(value.XAdvDevice)


def _pair_rows(table, glyph_order):
    # This family uses only a variable advance on the first glyph.
    if (table.ValueFormat1, table.ValueFormat2) != (0x44, 0):
        raise ValueError("Cannot represent this positioning as UFO kerning")
    if table.Format == 1:
        for first, pair_set in zip(table.Coverage.glyphs, table.PairSet):
            for pair in pair_set.PairValueRecord:
                yield first, pair.SecondGlyph, _kern(pair.Value1)
    elif table.Format == 2:
        right = defaultdict(list)
        for name in glyph_order:
            right[table.ClassDef2.classDefs.get(name, 0)].append(name)
        for first in table.Coverage.glyphs:
            idx = table.ClassDef1.classDefs.get(first, 0)
            for j, record in enumerate(table.Class1Record[idx].Class2Record):
                amount = _kern(record.Value1)
                if amount != (0, None):
                    for second in right[j]:
                        yield first, second, amount
    else:
        raise ValueError("Unexpected PairPos format")


def _context_pairs(table, lookups, glyph_order):
    if table.Format != 3 or table.BacktrackCoverage:
        raise ValueError("Unexpected contextual positioning")
    coverage = table.InputCoverage + table.LookAheadCoverage
    if len(coverage) == 3:
        return  # accent exceptions in features.fea
    if len(coverage) != 2:
        raise ValueError("Unexpected context length")
    record, = table.PosLookupRecord
    assert record.SequenceIndex == 0
    nested, = _tables(lookups[record.LookupListIndex])
    allowed = set(product(*(c.glyphs for c in coverage)))
    if hasattr(nested, 'ValueFormat1'):
        for first, second, amount in _pair_rows(nested, glyph_order):
            if (first, second) in allowed:
                yield first, second, amount
    else:
        assert nested.Format == 1 and nested.ValueFormat == 0x44
        for first, second in sorted(allowed):
            assert first in nested.Coverage.glyphs
            yield first, second, _kern(nested.Value)


def _anchor_info(table):
    if hasattr(table, 'MarkArray'):
        classes = ('top', 'cedilla', 'ogonek', 'bottom')
        assert table.ClassCount == len(classes)
        for glyph, rec in zip(table.MarkCoverage.glyphs, table.MarkArray.MarkRecord):
            yield glyph, '_' + classes[rec.Class], rec.MarkAnchor
        for glyph, rec in zip(table.BaseCoverage.glyphs, table.BaseArray.BaseRecord):
            for name, anchor in zip(classes, rec.BaseAnchor):
                if anchor is not None:
                    yield glyph, name, anchor
    else:
        # Marks above other marks use a different origin than marks on
        # letters. Keep both anchors, even when they happen to coincide.
        assert table.ClassCount == 1
        name = 'topstack' if 'uni0301' in table.Mark1Coverage.glyphs else 'bottomstack'
        for glyph, rec in zip(table.Mark1Coverage.glyphs, table.Mark1Array.MarkRecord):
            yield glyph, '_' + name, rec.MarkAnchor
        for glyph, rec in zip(table.Mark2Coverage.glyphs, table.Mark2Array.Mark2Record):
            yield glyph, name, rec.Mark2Anchor[0]


def _groups(pairs):
    # A group is safe only when the entire row (or column) matches across
    # the variation space, including the variation indices of every pair.
    groups = {}
    maps = []
    for side in (0, 1):
        profiles = defaultdict(dict)
        for key, value in pairs.items():
            profiles[key[side]][key[1-side]] = value
        by_profile = defaultdict(list)
        for name, profile in profiles.items():
            by_profile[frozenset(profile.items())].append(name)
        mapping = {}
        for members in by_profile.values():
            if len(members) > 1:
                members.sort()
                group = f'public.kern{side+1}.{members[0]}'
                groups[group] = members
                for name in members:
                    mapping[name] = group
        maps.append(mapping)
    compressed = {}
    left, right = maps
    for (a, b), value in pairs.items():
        key = (left.get(a, a), right.get(b, b))
        if compressed.setdefault(key, value) != value:
            raise ValueError(f"Conflicting kerning profiles for {key}")
    return groups, compressed


class Layout:
    """Compile symbolic positioning once, then sample many normalized locations."""

    def __init__(self, font):
        self.store = VarStoreInstancer(font['GDEF'].table.VarStore, font['fvar'].axes)
        table = font['GPOS'].table
        lookups = table.LookupList.Lookup
        order = font.getGlyphOrder()
        advances = defaultdict(list)
        self.anchors = defaultdict(list)
        for feature in table.FeatureList.FeatureRecord:
            for i in feature.Feature.LookupListIndex:
                lookup = lookups[i]
                if feature.FeatureTag == 'kern':
                    # Each PairPos lookup is additive. Contextual subtables
                    # are disjoint after restricting to two-glyph matches.
                    used = set()
                    for sub in _tables(lookup):
                        rows = (_pair_rows(sub, order) if hasattr(sub, 'ValueFormat1')
                                else _context_pairs(sub, lookups, order))
                        for first, second, value in rows:
                            pair = first, second
                            if pair not in used:
                                advances[pair].append(value)
                                used.add(pair)
                elif feature.FeatureTag in ('mark', 'mkmk'):
                    for sub in _tables(lookup):
                        for glyph, name, anchor in _anchor_info(sub):
                            self.anchors[glyph].append((
                                name, anchor.XCoordinate, _var(getattr(anchor, 'XDeviceTable', None)),
                                anchor.YCoordinate, _var(getattr(anchor, 'YDeviceTable', None))))
        self.pairs = {}
        for pair, records in advances.items():
            base = sum(x for x, _ in records)
            indices = tuple(sorted(idx for _, idx in records if idx is not None))
            if base or indices:
                self.pairs[pair] = (base, indices)
        self.groups, self.compressed = _groups(self.pairs)

    def at(self, location, *, expand=False):
        """Return UFO kerning and anchors. Use self.groups unless expand=True."""
        self.store.setLocation(location)
        cache = {None: 0}

        def delta(idx):
            if idx not in cache:
                cache[idx] = otRound(self.store[idx])
            return cache[idx]

        pairs = self.pairs if expand else self.compressed
        kerning = defaultdict(dict)
        for (a, b), (base, indices) in pairs.items():
            value = base + sum(delta(i) for i in indices)
            if value:
                kerning[a][b] = value
        anchors = {
            glyph: [dict(name=name, x=x+delta(dx), y=y+delta(dy))
                    for name, x, dx, y, dy in records]
            for glyph, records in self.anchors.items()
        }
        return dict(kerning), anchors
