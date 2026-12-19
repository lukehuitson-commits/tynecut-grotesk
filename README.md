# Tynecut Grotesk

![Tynecut Grotesk upright and italic with all seven named weights](documentation/specimen.png)

Tynecut Grotesk is a variable Latin sans serif designed by [Luke Huitson](https://www.lukehuitson.com). It takes its cues from the bridges between Newcastle and Gateshead. The arch turns up in the crossbars of A and H. The angled ends of the stems echo the cut edges of the steelwork.

The upright and italic share seven named weights. The italic has a single-storey a. At small sizes the joints open up and a short foot appears on the lowercase l to help distinguish it in a line of text.

## Using the fonts

[Desktop fonts](fonts/ttf) · [Web fonts](fonts/woff2) · [Interactive specimen](https://www.lukehuitson.com/tynecut-grotesk)

Install both TTFs for the full family. The WOFF2 files are for self-hosting on the web. Each style has three axes.

| Axis | Tag | Range | Default |
| --- | --- | --- | --- |
| Weight | wght | 300–900 | 400 |
| Sharpness | SHRP | 0–100 | 100 |
| Optical size | opsz | 7.5–16 pt | 16 pt |

## Sharpness

The Sharpness slider changes the angle of the mitre on selected strokes. Set it to 0 for square ends, 50 for a 14° cut or 100 for the full 28° cut. Look at the tops of the H and the l in High Level. The stems stay upright as the cut changes. The display drawing takes over at 15 pt, equivalent to 20 CSS pixels.

![High Level set in Medium at 0°, 14° and the default 28°](documentation/mitre.png)

The default numerals are proportional. Use `tnum` for aligned columns and `sups` for superscript figures. You can switch the following details independently.

| Stylistic set | Letter or symbol | Design |
| --- | --- | --- |
| ss07 | H | Straight crossbar |
| ss14 | I | Beam |
| ss15 | K | Keel |
| ss16 | X | Truss |
| ss17 | T | Bridge |
| ss18 | • | Nut |
| ss19 | A | Straight crossbar |

## Build

In a clean Python environment, run these commands in the project folder. The build was tested on macOS with Python 3.9, FontTools 4.60.2, NumPy 2.0.2 and Brotli 1.2.1.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
bash sources/build.sh
```

The editable drawings and spacing rules live in [sources](sources). The base constructions are in [sources/source](sources/source). [buildsource96.py](sources/buildsource96.py) applies the later refinements to the 8,000-unit drawings. [release96.py](sources/release96.py) completes the character set, sets the family metadata and reads the copyright notice in OFL.txt.

The build uses a temporary directory and checks the 2,000-unit output against the working drawings before writing both formats. It needs no prebuilt fonts. Intermediate names in the drawing scripts refer to earlier design studies. The only family exported is Tynecut Grotesk.

For the extended spacing, accents and tabular numeral tests, install HarfBuzz with its shared library and `hb-shape`, then run `bash sources/build.sh --proof`. To regenerate the two specimen images, install Node.js, `hb-view` and `rsvg-convert` and run `node documentation/specimen.mjs`.

## Axis mapping

The drawing scripts use internal mitre values measured in degrees. [sharpness.py](sources/sharpness.py) converts them to the registered [Sharpness axis](https://fonts.google.com/knowledge/glossary/shrp_axis) in both formats. It checks all 101 integer positions and the underlying variation tables. Every named weight defaults to the full 28° cut in both styles.

For development with earlier proofs, add `--keep-mitre` to the build command. This keeps the intermediate files using `TCUT` in `build/mitre`. The distributable files in `fonts` always use `SHRP`. Older CSS using `"TCUT" 14` can use `"SHRP" 50` with this release.

## Changelog

**1.101 · 19 December 2026**
Updated the copyright link in the desktop and web fonts. Added the reproducible specimen artwork and mapped the mitre to the Sharpness slider in both styles.

**1.100 · 19 December 2026**
Prepared the open-licensed family with upright and italic styles, 377 encoded characters per style, proportional and tabular figures and small-size adjustments.

## Credits and licence

Type design by Luke Huitson. This Font Software is licensed under the [SIL Open Font License, Version 1.1](OFL.txt). The [licence and FAQ](https://openfontlicense.org/) are also available online.
