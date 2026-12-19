"""Convert Tynecut's generated SHRP design into compatible UFO 3 sources.

Retain the precise support knots, including the one-tick adjustments in e,
oe and the rupee sign. Each non-extreme layer stores only the glyphs needed
there. The original scripts remain authoritative for production and layout.
"""
import argparse
import gzip
import io
from collections import defaultdict
from itertools import product
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.misc import plistlib
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOReader
from fontTools.ufoLib.glifLib import glyphNameToFileName, writeGlyphToString
from fontTools.varLib.models import supportScalar

from ufo_layout import Layout
from ufo_features import features

ROOT = Path(__file__).resolve().parents[1]
FAMILY = 'Tynecut Grotesk'
TAGS = ('wght', 'SHRP', 'opsz')
NAMES = ('Weight', 'Sharpness', 'Optical Size')
UNIT = 1 << 14
CORNERS = ((-UNIT, 0, UNIT), (-UNIT, 0), (-UNIT, 0))
DEFAULT = (0, 0, 0)
FULL = tuple(product(*CORNERS))


def normal(pos):
    return {tag: v / UNIT for tag, v in zip(TAGS, pos)}


def number(v):
    v = round(float(v), 9)
    return int(v) if v.is_integer() else v


def descriptor(font):
    doc = DesignSpaceDocument()
    doc.formatVersion = '5.0'
    axes = font['fvar'].axes
    assert tuple(a.axisTag for a in axes) == TAGS
    for axis, name in zip(axes, NAMES):
        lo, mid, hi = axis.minValue, axis.defaultValue, axis.maxValue
        points = []
        for v, mapped in sorted(font['avar'].segments[axis.axisTag].items()):
            if v > 0 and hi == mid:
                continue  # the unused positive sentinel of a one-sided axis
            u = mid + v * (mid - lo if v < 0 else hi - mid)
            # F2Dot14 quantizes 500 and 15 pt by a fraction of a unit.
            user = round(2 * u) / 2
            assert abs(user - u) < 0.015
            points.append((user, round(mapped * UNIT)))
        doc.addAxisDescriptor(tag=axis.axisTag, name=name, minimum=lo,
                              default=mid, maximum=hi, map=points)
    for inst in font['fvar'].instances:
        title = font['name'].getDebugName(inst.subfamilyNameID)
        loc = {a.name: a.map_forward(inst.coordinates[a.tag]) for a in doc.axes}
        doc.addInstanceDescriptor(name=FAMILY + ' ' + title, familyName=FAMILY,
                                  styleName=title, designLocation=loc)
    return doc


def style(pos, italic):
    weight, sharp, optical = pos
    words = ['Text'] if optical else []
    if sharp:
        words.append('Flat')
    if weight:
        words.append('Light' if weight < 0 else 'Black')
    if italic:
        words.append('Italic')
    return ' '.join(words) or 'Regular'


def info(font, pos, italic):
    name = font['name'].getDebugName
    o = font['OS/2']
    major, minor = name(5).split(' ')[1].split('.')
    return dict(familyName=FAMILY, styleName=style(pos, italic),
                versionMajor=int(major), versionMinor=int(minor),
                copyright=name(0), unitsPerEm=font['head'].unitsPerEm,
                ascender=o.sTypoAscender, descender=o.sTypoDescender,
                capHeight=o.sCapHeight, xHeight=o.sxHeight,
                italicAngle=font['post'].italicAngle,
                openTypeNameDesigner=name(9), openTypeNameDesignerURL=name(12),
                openTypeNameManufacturer=name(8), openTypeNameManufacturerURL=name(11),
                openTypeNameLicense=name(13), openTypeNameLicenseURL=name(14),
                openTypeHheaAscender=font['hhea'].ascent,
                openTypeHheaDescender=font['hhea'].descent,
                openTypeHheaLineGap=font['hhea'].lineGap,
                openTypeOS2TypoAscender=o.sTypoAscender,
                openTypeOS2TypoDescender=o.sTypoDescender,
                openTypeOS2TypoLineGap=o.sTypoLineGap,
                openTypeOS2WinAscent=o.usWinAscent, openTypeOS2WinDescent=o.usWinDescent,
                openTypeOS2WeightClass={-UNIT: 300, 0: 400, UNIT: 900}[pos[0]],
                openTypeOS2WidthClass=5, openTypeOS2Selection=[7, 8],
                openTypeOS2Type=[], openTypeOS2VendorID=o.achVendID)


def master_layers(font, layout):
    """Factor the actual per-glyph grid. Include all anchor breakpoints."""
    locations = defaultdict(list)
    regions = font['GDEF'].table.VarStore
    def anchor_supports(idx):
        data = regions.VarData[idx >> 16]
        for i, d in zip(data.VarRegionIndex, data.Item[idx & 65535]):
            if d:
                yield regions.VarRegionList.Region[i].VarRegionAxis
    grids = {}
    for glyph in font.getGlyphOrder():
        grid = [set(axis) for axis in CORNERS]
        for v in font['gvar'].variations.get(glyph, ()):
            for tag, triangle in v.axes.items():
                grid[TAGS.index(tag)].update(round(x * UNIT) for x in triangle)
        for _, _, dx, _, dy in layout.anchors.get(glyph, []):
            for idx in (dx, dy):
                if idx is None:
                    continue
                for support in anchor_supports(idx):
                    for axis, r in zip(grid, support):
                        axis.update(round(x * UNIT) for x in (r.StartCoord, r.PeakCoord, r.EndCoord))
        grids[glyph] = grid
    # A component in a sparse layer must use the drawing at the same
    # position. Extend the base grid before taking Cartesian products.
    glyf = font['glyf']
    for glyph, grid in grids.items():
        if glyf[glyph].isComposite():
            for part in glyf[glyph].components:
                assert not glyf[part.glyphName].isComposite()
                for axis, coords in zip(grids[part.glyphName], grid):
                    axis.update(coords)
    for glyph, grid in grids.items():
        for loc in product(*[sorted(g) for g in grid]):
            locations[loc].append(glyph)
    assert all(len(locations[p]) == len(font.getGlyphOrder()) for p in FULL)
    # Pack sparse layers with the closest non-default master. That leaves the
    # ordinary Regular and Italic directories easy to open on their own.
    sources = {p: [p] for p in FULL}
    for loc in sorted(locations):
        if loc not in sources:
            closest = min((p for p in FULL if p != DEFAULT),
                          key=lambda p: sum((x-y)**2 for x, y in zip(p, loc)))
            sources[closest].append(loc)
    return sources, locations


def axes_key(pos):
    return '.'.join(str(n) for n in pos)


class Drawing:
    def __init__(self, font, name, codes):
        self.glyph = font['glyf'][name]
        g = self.glyph
        self.name, self.codes = name, codes
        if g.isComposite():
            points = [(c.x, c.y) for c in g.components]
            self.components = [(c.glyphName, c.getComponentInfo()[1][:4]) for c in g.components]
        else:
            points = list(getattr(g, 'coordinates', []))
        width, bearing = font['hmtx'][name]
        assert bearing == getattr(g, 'xMin', 0)
        self.base = np.asarray(points + [(width, 0)], dtype=float)
        self.supports, pieces = [], []
        for v in font['gvar'].variations.get(name, []):
            assert v.coordinates[-4] == (0, 0) and None not in v.coordinates
            self.supports.append(v.axes)
            pieces.append(v.coordinates[:-4] + [v.coordinates[-3]])
        self.deltas = np.array(pieces, dtype=float)

    def at(self, loc, scalars):
        if not self.supports or loc == DEFAULT:
            return self.base
        values = [scalars[id(v)] for v in self.supports]
        return self.base + np.einsum('i,ijk->jk', values, self.deltas)

    def write(self, pts, anchors):
        def draw(pen):
            if self.glyph.isComposite():
                for (name, transform), (x, y) in zip(self.components, pts):
                    pen.addComponent(name, (*transform, number(x), number(y)))
            else:
                start = 0
                for end in getattr(self.glyph, 'endPtsOfContours', []):
                    pen.beginPath()
                    flags = self.glyph.flags
                    for i in range(start, end + 1):
                        prev = end if i == start else i - 1
                        kind = ('line' if flags[prev] & 1 else 'qcurve') if flags[i] & 1 else None
                        pen.addPoint((number(pts[i,0]), number(pts[i,1])), segmentType=kind)
                    pen.endPath()
                    start = end + 1
        attrs = SimpleNamespace(width=number(pts[-1,0]), unicodes=self.codes, anchors=anchors)
        return writeGlyphToString(self.name, attrs, draw, formatVersion=2).encode()


class Package:
    """Write uncompressed default masters and deterministic UFOZ archives."""
    def __init__(self, path):
        self.path = path
        self.archive = None
        if path.suffix == '.ufoz':
            self.archive = ZipFile(path, 'w')
        else:
            path.mkdir(parents=True)

    def put(self, filename, value):
        data = value if isinstance(value, bytes) else plistlib.dumps(value, sort_keys=True)
        if self.archive:
            info = ZipInfo(self.path.stem + '.ufo/' + filename, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            self.archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
        else:
            p = self.path / filename
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_bytes(data)

    def close(self):
        if self.archive:
            self.archive.close()


def export(path, dest):
    with TTFont(path) as f:
        doc = descriptor(f)
        italic = bool(f['head'].macStyle & 2)
        stem = 'TynecutGrotesk' + ('-Italic' if italic else '')
        order = f.getGlyphOrder()
        layout = Layout(f)
        packs, locations = master_layers(f, layout)
        codes = defaultdict(list)
        for code, name in sorted(f.getBestCmap().items()):
            codes[name].append(code)
        drawings = {n: Drawing(f, n, codes[n]) for n in order}
        unique = defaultdict(list)
        for drawing in drawings.values():
            for support in drawing.supports:
                unique[tuple(sorted(support.items()))].append(id(support))
        names, used = {}, set()
        for n in order:
            names[n] = glyphNameToFileName(n, used)
            used.add(names[n].lower())
        print(stem, len(packs), 'masters,', len(locations), 'locations,',
              sum(map(len, locations.values())), 'glyphs', flush=True)
        for pos, chunks in sorted(packs.items(), key=lambda x: (x[0]!=DEFAULT, x[0])):
            regular = pos == DEFAULT
            label = style(pos, italic)
            filename = 'TynecutGrotesk-' + label.replace(' ', '') + ('.ufo' if regular else '.ufoz')
            out = Package(dest / filename)
            if regular:
                # Layer-specific variable positioning is not part of the UFO
                # kerning model. Preserve these tables in editable TTX form
                # alongside the standard master kerning, anchors and features.
                xml = io.BytesIO()
                f.saveXML(xml, tables=['GDEF','GPOS'], newlinestr='\n')
                out.put('data/com.lukehuitson.tynecut/positioning.ttx.gz', gzip.compress(xml.getvalue(), mtime=0))
            out.put('metainfo.plist', dict(creator='com.lukehuitson.tynecut', formatVersion=3))
            out.put('fontinfo.plist', info(f, pos, italic))
            out.put('lib.plist', {'public.glyphOrder': order})
            out.put('features.fea', features(f, normal(pos)).encode())
            out.put('groups.plist', layout.groups)
            layers = []
            for location in chunks:
                full = location == pos
                key = axes_key(location)
                layer = 'public.default' if full else 'support.' + key
                folder = 'glyphs' if full else 'glyphs.' + key
                layers.append([layer, folder])
                loc = normal(location)
                kerning, anchors = layout.at(loc)
                if full:
                    out.put('kerning.plist', kerning)
                origin = regular and full
                doc.addSourceDescriptor(filename=filename, name=stem + '.' + key,
                    familyName=FAMILY, styleName=label, designLocation=dict(zip(NAMES,location)),
                    layerName=None if full else layer, copyLib=origin, copyInfo=origin,
                    copyFeatures=origin, copyGroups=origin, muteKerning=not full, muteInfo=not full)
                members = locations[location]
                out.put(folder + '/contents.plist', {g: names[g] for g in members})
                scalars = {}
                for tent, ids in unique.items():
                    value = supportScalar(loc, dict(tent))
                    scalars.update(dict.fromkeys(ids, value))
                for n in members:
                    d = drawings[n]
                    out.put(folder + '/' + names[n], d.write(d.at(location, scalars), anchors.get(n, [])))
            out.put('layercontents.plist', layers)
            out.close()
            with UFOReader(dest / filename) as r:
                r.readInfo(SimpleNamespace())
                assert len(r.getLayerNames()) == len(layers)
                assert set(r.getGlyphSet().keys()) == set(order)
                assert r.readGroups() == layout.groups
                assert r.readKerning()
                assert r.readFeatures() == features(f, normal(pos))
            print('Checked',filename, len(layers),'layers',flush=True)
        doc.write(dest / (stem + '.designspace'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fonts', type=Path, default=ROOT/'fonts/ttf')
    parser.add_argument('--output', type=Path, default=ROOT/'build/ufo')
    args = parser.parse_args()
    paths = sorted(args.fonts.glob('TynecutGrotesk*.ttf'))
    if len(paths) != 2:
        parser.error('Expected exactly two Tynecut Grotesk variable TTFs.')
    if args.output.exists() and any(args.output.iterdir()):
        parser.error('Use a fresh output folder to protect existing UFO edits.')
    args.output.mkdir(exist_ok=True, parents=True)
    for p in paths:
        export(p, args.output)


if __name__ == '__main__':
    main()
