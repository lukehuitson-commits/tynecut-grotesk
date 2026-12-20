# Tynecut Grotesk on Google Fonts

The intended catalogue entry is one family, **Tynecut Grotesk**, designed by Luke Huitson. The two variable TTFs cover upright and italic. Each has 430 glyphs and 377 encoded characters, including the full Google Fonts Latin Core set. The licence is [SIL OFL 1.1](../OFL.txt).

[About text](article/ARTICLE.en_us.html) · [Specimen](article/01-tynecut.png) · [Sharpness example](article/05-sharpness.png) · [Interactive specimen](https://www.lukehuitson.com/tynecut-grotesk)

## Axis defaults

| Axis | Range | Intended default |
| --- | --- | --- |
| Weight (`wght`) | 300–900 | 400 |
| Sharpness (`SHRP`) | 0–100 | 100, a 28° cut |
| Optical size (`opsz`) | 7.5–16 pt | 16 pt |

In the [catalogue metadata](https://googlefonts.github.io/gf-guide/metadata.html#registry_default_overrides), the intended values for the two axes with nonstandard defaults are as follows.

```textproto
registry_default_overrides {
  key: "SHRP"
  value: 100
}
registry_default_overrides {
  key: "opsz"
  value: 16
}
```

Catalogue overrides describe the intended service defaults. They cannot change the default inside a downloaded TTF or register a new fallback name. The final subset list and service defaults still need to be checked in the catalogue package.

## Reproducing the Sharpness tests

The release in [fonts/ttf](../fonts/ttf) opens at the full 28° cut. The browser edition of [Fontspector 1.6.0](https://fonttools.github.io/fontspector/) recognises one named fallback on the Sharpness axis, **Default at 0**. Two checks flag each release font. One checks the names in STAT and the other checks whether the fvar default has a registered fallback.

These optional commands generate local test pairs in ignored build folders. They leave the releases untouched. Keep the two styles of a single test together. All tests share the release family name, so avoid installing them alongside the release.

```sh
python3 sources/googlefonts_candidate.py --keep-cut
python3 sources/googlefonts_candidate.py
```

| Test | Installed default | Google Fonts browser profile, both TTFs |
| --- | --- | --- |
| Submission 1.101, 20 December 2026 | 28° | 4 failures, 12 warnings |
| Updated STAT names in `build/googlefonts-cut` | 28° | 2 failures, 12 warnings |
| Updated STAT and rebased variation data in `build/googlefonts-square` | 0° | 0 failures, 12 warnings |

The last test keeps the whole slider, including the 28° drawing at Sharpness 100. It changes how the font looks when the application sets no Sharpness value. The script verifies the geometry and widths at every interpolation breakpoint and at all 101 integer Sharpness settings for Regular. Use the normal release if the installed default must remain 28°.

The italic TTF is 1.21 MB, above the 1.05 MB recommended by Fontspector. The other warnings cover the provisional vendor ID, points near height guides, the width of Æ, optional language coverage, subset metadata and overlapping segments in the display drawing of l and related glyphs. The small-size foot of l collapses at display sizes. Its points are needed for interpolation.

These tests cover the font files. A Google Fonts review would also consider the build and the complete catalogue package. See the [onboarding guide](https://googlefonts.github.io/gf-guide/onboarding.html).
