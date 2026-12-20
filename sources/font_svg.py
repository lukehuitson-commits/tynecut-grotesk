"""Baseline-anchored SVG paths from a variable font, shaped with HarfBuzz.

Only font outlines are used; x/baseline are SVG pixel coordinates.  Set
``ink_center=True`` to center an individual grid character by its ink width
without changing its vertical baseline.
"""
from __future__ import annotations

import ctypes as C
from ctypes.util import find_library
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen


class _Info(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in
                ('codepoint', 'mask', 'cluster', 'var1', 'var2')]


class _Position(C.Structure):
    _fields_ = [(k, C.c_int32) for k in
                ('x_advance', 'y_advance', 'x_offset', 'y_offset')] + [('var', C.c_uint32)]


class _Variation(C.Structure):
    _fields_ = [('tag', C.c_uint32), ('value', C.c_float)]


class _Feature(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in ('tag', 'value', 'start', 'end')]


def _tag(s):
    return int.from_bytes(s.encode('ascii'), 'big')


_hb = C.CDLL(find_library('harfbuzz'))


def _bind(name, restype, *argtypes):
    fn = getattr(_hb, name)
    fn.restype, fn.argtypes = restype, argtypes
    return fn


_blob_create = _bind('hb_blob_create_from_file_or_fail', C.c_void_p, C.c_char_p)
_blob_destroy = _bind('hb_blob_destroy', None, C.c_void_p)
_face_create = _bind('hb_face_create', C.c_void_p, C.c_void_p, C.c_uint)
_face_destroy = _bind('hb_face_destroy', None, C.c_void_p)
_font_create = _bind('hb_font_create', C.c_void_p, C.c_void_p)
_font_destroy = _bind('hb_font_destroy', None, C.c_void_p)
_ot_funcs = _bind('hb_ot_font_set_funcs', None, C.c_void_p)
_font_scale = _bind('hb_font_set_scale', None, C.c_void_p, C.c_int, C.c_int)
_font_vars = _bind('hb_font_set_variations', None, C.c_void_p,
                   C.POINTER(_Variation), C.c_uint)
_buffer_create = _bind('hb_buffer_create', C.c_void_p)
_buffer_destroy = _bind('hb_buffer_destroy', None, C.c_void_p)
_buffer_add = _bind('hb_buffer_add_utf8', None, C.c_void_p, C.c_char_p,
                   C.c_int, C.c_uint, C.c_int)
_buffer_guess = _bind('hb_buffer_guess_segment_properties', None, C.c_void_p)
_feature_parse = _bind('hb_feature_from_string', C.c_int, C.c_char_p,
                       C.c_int, C.POINTER(_Feature))
_shape = _bind('hb_shape', None, C.c_void_p, C.c_void_p,
              C.POINTER(_Feature), C.c_uint)
_infos = _bind('hb_buffer_get_glyph_infos', C.POINTER(_Info),
              C.c_void_p, C.POINTER(C.c_uint))
_positions = _bind('hb_buffer_get_glyph_positions', C.POINTER(_Position),
                  C.c_void_p, C.POINTER(C.c_uint))


class FontSVG:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.font = TTFont(self.path)
        self.upem = self.font['head'].unitsPerEm
        self.order = self.font.getGlyphOrder()
        self._sets = {}
        self._blob = _blob_create(bytes(self.path))
        if not self._blob:
            raise OSError(f'Could not load font: {self.path}')
        self._face = _face_create(self._blob, 0)

    def close(self):
        if getattr(self, '_face', None):
            _face_destroy(self._face)
            _blob_destroy(self._blob)
            self._face = self._blob = None
            self.font.close()

    def __del__(self):
        self.close()

    def _glyph_set(self, weight):
        if weight not in self._sets:
            self._sets[weight] = self.font.getGlyphSet(
                location={'wght': weight, 'SHRP': 100, 'opsz': 16})
        return self._sets[weight]

    def shape(self, text, weight=400, features=None):
        """Return (glyph records, total x advance), in font units.

        A record is ``(glyph_name, x_origin, y_origin, x_advance)``.
        Features accept a dict such as ``{'ss14': 1}`` or a sequence of
        HarfBuzz feature strings such as ``['ss14=1', 'kern=1']``.
        """
        hbfont = _font_create(self._face)
        buf = _buffer_create()
        try:
            _ot_funcs(hbfont)
            _font_scale(hbfont, self.upem, self.upem)
            variations = (_Variation * 3)(
                _Variation(_tag('wght'), weight),
                _Variation(_tag('SHRP'), 100),
                _Variation(_tag('opsz'), 16))
            _font_vars(hbfont, variations, 3)
            encoded = text.encode('utf-8')
            _buffer_add(buf, encoded, len(encoded), 0, len(encoded))
            _buffer_guess(buf)
            if isinstance(features, dict):
                features = [f'{k}={int(v)}' for k, v in features.items()]
            parsed = []
            for value in features or []:
                f = _Feature()
                b = value.encode('ascii')
                if not _feature_parse(b, len(b), C.byref(f)):
                    raise ValueError(f'Invalid OpenType feature: {value}')
                parsed.append(f)
            feats = (_Feature * len(parsed))(*parsed) if parsed else None
            _shape(hbfont, buf, feats, len(parsed))
            count = C.c_uint()
            infos = _infos(buf, C.byref(count))
            positions = _positions(buf, C.byref(count))
            glyphs, x, y = [], 0, 0
            for i in range(count.value):
                p = positions[i]
                glyphs.append((self.order[infos[i].codepoint],
                               x + p.x_offset, y + p.y_offset, p.x_advance))
                x += p.x_advance
                y += p.y_advance
            return glyphs, x
        finally:
            _buffer_destroy(buf)
            _font_destroy(hbfont)

    def _drawing(self, text, weight, features):
        glyphs, advance = self.shape(text, weight, features)
        gs = self._glyph_set(weight)
        svg = SVGPathPen(gs)
        bounds = BoundsPen(gs)
        for name, x, y, _ in glyphs:
            matrix = (1, 0, 0, 1, x, y)
            gs[name].draw(TransformPen(svg, matrix))
            gs[name].draw(TransformPen(bounds, matrix))
        return svg.getCommands(), bounds.bounds, advance

    def text_bounds(self, text, size, weight=400, features=None):
        """Ink bounds (left, top, right, bottom) relative to baseline (0,0)."""
        _, bounds, _ = self._drawing(text, weight, features)
        if bounds is None:
            return None
        x0, y0, x1, y1 = bounds
        s = size / self.upem
        return x0 * s, -y1 * s, x1 * s, -y0 * s

    def paths(self, text, size, x, baseline, weight=400, features=None,
              align='left', *, ink_center=False, fill=None):
        """Draw text with a fixed baseline, optionally centering its ink in x.

        ``align='right'`` right-aligns its advance to x; ``align='center'``
        centers its advance on x.  ``ink_center=True`` instead centers the
        visible ink on x, which is useful for grid cells.
        """
        d, bounds, advance = self._drawing(text, weight, features)
        if not d:
            return ''
        s = size / self.upem
        if ink_center:
            x -= (bounds[0] + bounds[2]) * .5 * s
        elif align == 'right':
            x -= advance * s
        elif align == 'center':
            x -= advance * .5 * s
        elif align != 'left':
            raise ValueError('align must be left, right or center')
        color = '' if fill is None else f' fill="{escape(fill, quote=True)}"'
        return (f'<path transform="translate({x:.6f} {baseline:.6f}) '
                f'scale({s:.9f} {-s:.9f})" d="{d}"{color}/>')
