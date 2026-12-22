"""Main-master advances and optical pair deltas, in an 8000-unit em."""
import string
import unicodedata
from itertools import product
from fontTools.varLib.models import VariationModel
from kern76 import add_lookup
from text81 import profile, variants

def weight_profile():
    # A real change at the default master, fading out before heavy cuts.
    k=(700-350)/(900-350)
    yield {},1
    for high in ((0,k,1),(k,1,1)):
        yield {'wght':high},-1

# Fixed-point normalised coordinates for the 10–12px plateau and 14px stop.
SMALL_OPSZ = ((-1, -1, -13107/16384), (-1, -13107/16384, -9830/16384))
READING_OPSZ = (-6553/16384, -1638/16384, 0)

def reading_profile():
    # 12, 15 and 16 pt in the final optical map. Leave both the small
    # size and the default display drawing intact. Fade out by Bold.
    for region, sign in weight_profile():
        yield dict(region, opsz=READING_OPSZ), sign

def display_profile():
    # Text already has its own corrected values. Interpolate the difference
    # over 14–20px without stacking a second correction at 10px or 14px.
    yield from weight_profile()
    for zone,sign in profile():
        yield zone,-sign

BEARINGS={'c':-80,'y':-80,'r':-48,'f':-48}
# The following are additive. Keep the earlier pair corrections, notably
# ll and in. The preceding glyph retains its spacing before i, including fi.
DISPLAY_RIGHT={'i':40,'l':48,'g':48}
DISPLAY_LEFT={'p':40}

# 10px only. Figures are keyed by encoded glyphs, never by tabular or
# superscript alternates. Do not tighten 43, 44, 45 or the decimal point.
TINY={
    'Kn':-224, 'rf':-64, 'Wh':-112, 'My':-80, 'Le':-64,
    '01':-88, '11':-72, '21':-208, '31':-72, '41':-152,
    '51':-144, '61':-88, '71':-64, '81':-96, '91':-88,
    '13':-48, '14':-64, '17':-72, '46':-104
}

# Net changes against the prior base, including any new right bearing.
# Each entry gives the straight and fully cut values respectively.
DISPLAY={
    'ry':(-408,-488),'rv':(-232,-304),'rw':(-216,-264),
    'rf':(-208,-56),'rm':(-104,-104),'rs':(-200,-200),
    'ff':(-200,-152),'fi':(-112,-112),'fr':(-96,-96),
    'Th':(-136,-96),'I’':(-320,-320),"I'":(-320,-320),
    'in':(32,32),'ll':(32,32),'lm':(40,40),'di':(88,88),
    'ct':(-144,-144)
}
for c in string.ascii_lowercase:
    d=-312 if c in 'acdegoqs' else -272
    if c in 'mnr':d=-328
    if c in 'vw':d=-368
    if c in 'aeyz':d=-224
    if c=='g':d=-208
    DISPLAY['K'+c]=(d,d)
for c in 'vwy':
    DISPLAY['E'+c]=(-280,-280)
    DISPLAY['k'+c]=(-200,-200)

def display_pairs(italic):
    # The closer upright ry needs less correction in the sloped design.
    # Vary ff with the mitre to protect the gap between the crossbars.
    if italic:
        return {**DISPLAY, 'ry':(-360,-440), 'ff':(-160,-168)}
    return DISPLAY

# Adjust individual pairs independently of the base spacing. Each row runs from
# Regular (also Light) through Bold to Black. The square Black k already
# comes close to y, while the full mitre opens up a substantial gap.
# Rows: display square, display cut, 10px square, 10px cut.
OPTICAL_PAIRS={
    'ky': ((-224,-176,0),(-336,-448,-448),(-144,-176,-8),(-232,-416,-416)),
    'By': ((-200,-184,-136),(-304,-304,-304),(-128,-120,-96),(-192,-208,-216)),
    'yk': ((-64,-64,-40),(-64,-64,-40),(-80,-80,-64),(-80,-80,-64)),
    # Flat-ended diagonals nearly meet at Black, especially in italic.
    'xy': ((-144,-96,0),(-256,-264,-240),(-96,-80,-16),(-156,-176,-160)),
    'sy': ((-144,-136,-120),(-144,-136,-120),(-88,-88,-80),(-88,-88,-80)),
    'Ly': ((-272,-248,-216),(-272,-240,-192),(-176,-168,-144),(-176,-152,-128)),
    'Sy': ((-152,-128,-96),(-208,-192,-160),(-96,-80,-64),(-136,-120,-96)),
    'KY': ((-216,-160,0),(-400,-400,-376),(-144,-128,-48),(-264,-272,-256)),
    'XY': ((-192,-144,-24),(-320,-320,-296),(-128,-112,-48),(-208,-208,-192)),
    'YX': ((-192,-144,-24),(-320,-320,-296),(-128,-112,-48),(-208,-208,-192)),
    'Yv': ((-136,-120,-88),(-240,-232,-208),(-88,-80,-56),(-152,-144,-136)),
    # Al has a wider gap in text. At 12px the optical mix is 80% text,
    # giving an extra -128 in the 2k proof at Light and Regular.
    'Al': ((-352,-272,-192),(-352,-272,-192),(-552,-328,-248),(-552,-328,-248)),
    # The 15px optical position is halfway between the two
    # masters, so Light and Regular close by 36 production units there.
    'Cu': ((-112,-80,-48),(-112,-80,-48),(-176,-112,-64),(-176,-112,-64)),
    # Close more on the a side. Preserve clearance where the
    # square ends of the heavier x approach a vertical stem.
    'ax': ((-144,-104,-48),(-192,-176,-160),(-112,-88,-48),(-144,-144,-128)),
    'xi': ((-80,-56,-32),(-112,-104,-96),(-64,-48,-32),(-80,-80,-72)),
    # Keep the approved 17px spacing through the optical transition.
    # Leave a little more room at the square cut and heavier weights.
    'at': ((-80,-72,-64),(-96,-88,-80),(-80,-72,-64),(-96,-88,-80)),
    # Give the dot room under the upper arm of V. Keep more space in
    # the square cuts and the heaviest weights, especially before v.
    'Vi': ((-272,-208,-144),(-336,-288,-240),(-176,-136,-96),(-216,-184,-156)),
    'iv': ((-144,-128,-96),(-192,-176,-144),(-96,-84,-64),(-128,-112,-96)),
}

def optical_pairs(italic=False, pairs=OPTICAL_PAIRS):
    weights=(0,(700-350)/(900-350),1)
    locations=[{axis:x for axis,x in zip(('wght','opsz','TCUT'),(w,o,t)) if x}
               for o,t,w in product((0,-1),(-1,0),weights)]
    model=VariationModel(locations)
    for pair,rows in pairs.items():
        # The single-storey italic a already comes closer to the bar of t.
        divisor = 2 if italic and pair == 'at' else 1
        deltas=model.getDeltas([n//divisor for row in rows for n in row])
        yield pair,list(zip(model.supports,deltas))

# Extra tightening at Regular display, in 2000-unit proof coordinates.
# Both directions are independent. For example, AH already has a kern.
CAPITAL_A = {
    'AA':92, 'AJ':104, 'AS':52, 'AU':80, 'AX':96, 'BA':44,
    'EA':36, 'HA':80, 'IA':80, 'JA':56, 'KA':96, 'MA':80, 'NA':80,
    'RA':68, 'SA':40, 'UA':80, 'VA':32, 'XA':96, 'YA':32,
}

def italic_ma_rt(weights, sizes, base_ma):
    # Include Light explicitly. The incoming MA grid starts at Regular,
    # whose original adjustment also applies to Light.
    weights = (-1,) + weights
    base_ma = base_ma[:len(sizes)] + base_ma
    locations = [{k:v for k,v in zip(('TCUT','wght','opsz'), loc) if v}
                 for loc in product((-1,0), weights, sizes)]
    model = VariationModel(locations)

    # Extra MA tightening to match AR at the nearest edges, in 2k units.
    # Rows are the square and 28-degree cuts at 10, 14 and 20px.
    # Columns run Light through Black. Interpolate the 17px position.
    rows = (
        ((27,31,39,45,51,52,54), (31,37,42,46,51,52,50), (37,44,46,48,50,47,46)),
        ((33,39,47,55,65,72,80), (41,46,50,58,67,73,78), (48,56,58,64,70,74,79)),
    )
    ma = []
    for cut in rows:
        extra = [n for a,b,c in zip(*cut) for n in (a,b,(b+c)/2,c)]
        ma.extend(v - 4*n for v,n in zip(base_ma,extra))
    yield 'MA', list(zip(model.supports,model.getDeltas(ma)))

    # The top of the square T sits closer to the bowl of R. Reduce the
    # display correction in small text, as for the other capital pairs.
    rt = [-4*round(n*scale) for row in ((72,68,64,60,54,49,44),
                                       (92,90,87,84,81,78,76))
          for n in row for scale in (.55,.72,.86,1)]
    yield 'RT', list(zip(model.supports,model.getDeltas(rt)))


def capital_and_x_pairs(italic=False):
    # Design positions in the original normalised weight space.
    # Regular through Black, crossed with 10, 14, 17 and 20px.
    weights = (0, 50/550, 200/550, 350/550, 450/550, 1)
    sizes = (-1, -.6, -.3, 0)
    model = VariationModel([{k:v for k,v in (('wght',w),('opsz',o)) if v}
                            for w,o in product(weights,sizes)])
    # Taper more quickly where the feet already approach in heavier cuts.
    close = (1, .8, .62, .4, .23, 0)
    normal = (1, .95, .88, .8, .7, .6)
    for pair,amount in {**CAPITAL_A, 'ax':12, 'xi':16}.items():
        scale = close if pair in ('AA','KA','RA','AX','XA','ax','xi') else normal
        # The original ax and xi adjustments reach full strength at 17px.
        size = (0,0,1,1) if pair in ('ax','xi') else (.55,.72,.86,1)
        values = [-4*round(amount*w*o) for w,o in product(scale,size)]
        if pair == 'MA' and italic:
            yield from italic_ma_rt(weights, sizes, values)
        elif pair == 'RA' and not italic:
            # Add to the original RA kern. The square feet need 24 more
            # units of clearance than the cut feet at display sizes.
            extra = (40, 38, 35, 32, 28, 24)
            full = [v - 4*round(d*o) for v,(d,o) in zip(values,product(extra,size))]
            flat = [v - 4*round((d-24)*o) for v,(d,o) in zip(values,product(extra,size))]
            terms = list(zip(model.supports,model.getDeltas(full)))
            relief = model.getDeltas([a-b for a,b in zip(flat,full)])
            terms.extend((dict(zone,TCUT=(-1,-1,0)),d)
                         for zone,d in zip(model.supports,relief) if d)
            yield pair,terms
        else:
            yield pair,list(zip(model.supports,model.getDeltas(values)))

    # Keep K equally close to the straight stems of E and L. Both
    # square Black pairs already have a correction in the original design.
    k_stem = ((-352,-256,0),(-384,-288,-160),(-192,-144,0),(-224,-176,-96))
    # M and N have similar right stems. Preserve the space at the top
    # of Y in Black with square ends, particularly in italic.
    stem_y = ((-224,-128,0),(-288,-208,-144),(-128,-80,0),(-160,-120,-80))
    # The entry stems of r, n and m sit at the same distance from A.
    # This profile includes the 10px fit, replacing the old An exception.
    a_stem = ((-192,-128,-72),(-192,-144,-96),(-112,-80,-40),(-112,-88,-56))
    # The round O recedes beside the leg of R. These edges are unchanged
    # by Sharpness. Keep more space in text and allow for the italic lean.
    ro_display = (-128,-144,-160) if italic else (-176,-192,-208)
    ro_text = (-64,-72,-88) if italic else (-104,-112,-128)
    yield from optical_pairs(pairs={
        'RO': (ro_display,ro_display,ro_text,ro_text),
        'KE': k_stem, 'KL': k_stem,
        'MY': stem_y, 'NY': stem_y,
        # The upper tips of TY approach at heavy weights, especially
        # with the alternate T. Preserve the Black spacing at every cut.
        'TY': ((-160,-64,0),(-192,-80,0),(-96,-40,0),(-112,-48,0)),
        # In the reverse pair the cut T starts closer to Y than the
        # square one. Leave the alternate T clearance intact in Black.
        'YT': ((-160,-64,0),(-128,-48,0),(-96,-40,0),(-80,-32,0)),
        'VI': ((-224,-168,-112),(-256,-192,-144),(-128,-96,-64),(-144,-112,-80)),
        'KS': ((-304,-240,-176),(-304,-240,-176),(-176,-144,-104),(-176,-144,-104)),
        # Additional to the original KY kern. Keep the square Black tips
        # where they are, with more room to tighten at the full mitre.
        'KY': ((-128,-48,0),(-128,-96,-64),(-80,-32,0),(-80,-56,-40)),
        # The k diagonals leave extra space before the i stem.
        # Small text has a base kern already. Leave square Black alone.
        'ki': ((-160,-80,0),(-224,-176,-128),(-80,-40,0),(-112,-88,-64)),
        # Close Ex by 40 units at 16px and 48 at 20px in Regular.
        # The bottom arm of E already approaches x in square Black.
        'Ex': ((-192,-96,0),(-192,-128,-64),(-112,-56,0),(-112,-72,-40)),
        'Ar': a_stem, 'An': a_stem, 'Am': a_stem,
        # Both styles use the same correction. Ease off at the square
        # end to keep the bridge T clear of S in the heaviest weight.
        'ST': ((-256,-176,-80),(-368,-288,-192),(-144,-104,-40),(-216,-168,-112)),
        # Close the space between the diagonal and the following stem.
        # The square Y comes closer to N at the top, especially in Black.
        'YN': ((-288,-192,-64),(-352,-288,-192),(-176,-112,-40),(-208,-176,-112)),
        'yn': ((-192,-144,-48),(-224,-176,-80),(-112,-88,-32),(-136,-104,-48)),
        # SW already has a base pair. Lowercase w has an angled entry.
        'SW': ((-224,-192,-144),(-224,-192,-144),(-136,-112,-88),(-136,-112,-88)),
        'Sw': ((-192,-144,-80),(-272,-224,-160),(-112,-88,-48),(-160,-136,-96)),
        # The leg of R approaches the lower bar of the beam I at square cuts.
        ('R','I.beam'): ((-256,-176,-80),(-320,-272,-208),(-152,-104,-48),(-192,-160,-128)),
        # The diagonal of A leaves room beside the stem of f. Both A
        # designs share the same foot, which sits closer at square cuts.
        'Af': ((-288,-224,-160),(-352,-288,-224),(-176,-136,-96),(-224,-176,-136)),
    })
    # The leg of italic R leaves more space beside S. The facing edges
    # are independent of the cut angle in both styles.
    if italic:
        rs_display, rs_text = (-256,-256,-192), (-144,-128,-96)
    else:
        rs_display, rs_text = (-256,-224,-192), (-144,-128,-112)
    for pair, terms in optical_pairs(pairs={
        'RS': (rs_display, rs_display, rs_text, rs_text),
    }):
        if not italic:
            # Keep the upright fit through SemiBold and in text up to
            # 14px. Close by another 32 production units at Bold display,
            # tapering to 16 in Black.
            semibold, bold, _, black = weights[2:]
            for support, amount in (((semibold, bold, black), 32),
                                    ((bold, black, black), 16)):
                terms.append((dict(wght=support), -4 * amount))
                for zone, sign in profile():
                    if 'wght' not in zone:
                        terms.append((dict(zone, wght=support), 4 * amount * sign))
        yield pair, terms

    # The lower-case t has its own fit after capital S. Its crossbar
    # projects further towards the S at high weights with a full cut.
    yield from optical_pairs(pairs={
        'St': ((-224,-160,-112),(-240,-104,-32),(-96,-72,-48),(-104,-48,-16)),
    })
    # Proportional figures only. Values here are the extra tightening in
    # production units at Light/Regular, Bold and Black. Leave fixed cells
    # and superscripts alone. Keep more room at small optical sizes.
    figures = {
        '20': (40,28,20), '23': (60,36,20), '25': (40,24,12),
        '26': (48,36,28), '27': (44,22,8),  '28': (68,46,32),
        '29': (18,12,8),
    }
    # The slant and the cut end of the 7 leave extra space beside the 6.
    flat = (96,60,36) if italic else (88,52,32)
    cut = (112,80,56) if italic else (100,72,52)

    def figure_rows(square, angled):
        return tuple(tuple(-4 * round(n * scale) for n in row)
                     for scale in (1, 1/3) for row in (square, angled))

    yield from optical_pairs(pairs={
        **{pair: figure_rows(row, row) for pair,row in figures.items()},
        '67': figure_rows(flat, cut),
    })
    if italic:
        # The r shoulder sits close to y in lighter display weights.
        # Add 28 production units in Regular and 24 in Medium, fading
        # to zero by Bold. Keep the separate text spacing through 14px.
        yield 'ry', [(zone,112*sign) for zone,sign in display_profile()]
        # Fit the diagonal leg of R against the single-storey a.
        # Neither facing edge moves with the cut angle.
        ra_display, ra_text = (-256,-208,-160), (-152,-120,-96)
        # Italic e and single-storey a leave extra white before s.
        # Keep the display fit at every weight and ease it for small text.
        es_display, es_text = (-112,)*3, (-64,)*3
        as_display, as_text = (-80,)*3, (-48,)*3
        yield from optical_pairs(pairs={
            'Ra': (ra_display,ra_display,ra_text,ra_text),
            'es': (es_display,es_display,es_text,es_text),
            'as': (as_display,as_display,as_text,as_text),
        })
    else:
        # Open the upright shoulder by 40 production units in Light and
        # Regular display. Preserve the text fit through 14px and all
        # sizes at Bold and above, where ry already matches rv.
        yield 'ry', [(zone,160*sign) for zone,sign in display_profile()]
        # Match the angled crossbar gaps of ff and tt in heavy uprights.
        # Leave the original fit through SemiBold. The gap difference is
        # independent of optical size and cut, with ExtraBold halfway
        # between the Bold and Black corrections (24, 29, 34 in 2k units).
        semibold, bold, _, black = weights[2:]
        yield 'ff', [({'wght': (semibold, bold, black)}, -4 * 24),
                     ({'wght': (bold, black, black)}, -4 * 34)]
        # Match the entry of p to n and m after A. Account for the
        # extra left bearing on p in lighter display weights and the
        # smaller gap in the text drawings.
        ap_text = ((-88,-68,-28), (-88,-76,-44))
        for pair, terms in optical_pairs(pairs={'Ap': (*a_stem[:2], *ap_text)}):
            # A lookup has one base advance. Combine both default deltas
            # before adding the variation terms for the left bearing.
            base = sum(value for zone, value in terms if not zone)
            adjusted = [({}, base - DISPLAY_LEFT['p'])]
            adjusted.extend((zone, value) for zone, value in terms if zone)
            adjusted.extend((zone, -DISPLAY_LEFT['p'] * sign)
                            for zone, sign in display_profile() if zone)
            yield pair, adjusted
        # The square end of the t bar sits closer to the curve of s.
        # Keep more room at small sizes at both ends of the cut axis.
        yield from optical_pairs(pairs={
            'st': ((-64,)*3, (-144,)*3, (-36,)*3, (-80,)*3),
        })
        # The open sides of proportional 92 leave a wide gap at display
        # sizes. Ease the correction in text and leave fixed cells alone.
        figures_display, figures_text = (-192,) * 3, (-64,) * 3
        # The bowl of G recedes beside A at both cuts. Tighten by 90
        # production units at display sizes and by 50 in the smallest text.
        ga_display, ga_text = (-360,) * 3, (-200,) * 3
        # Open the gap between the crossbar of t and the double-storey a.
        # The single-storey italic a has a different approach to the bar.
        yield from optical_pairs(pairs={
            '92': (figures_display,figures_display,figures_text,figures_text),
            'GA': (ga_display,ga_display,ga_text,ga_text),
            'ta': ((64,64,32),(64,80,64),(40,40,24),(40,48,40)),
        })


def diagonal_spacing():
    # Additional tightening in 2k units at square and full cuts. The two
    # sides of i start with different spacing. Keep the existing fit
    # through 14px and taper the display adjustments out by Bold.
    stems = dict.fromkeys(('x' + c for c in 'bhkmnpru'), (36, 52))
    text = {
        'ix': (64, 80), 'xi': (48, 64), 'xl': (56, 72),
        'sx': (36, 36), 'xs': (48, 48), 'xx': (24, 56),
        **stems,
        **dict.fromkeys((c + 'x' for c in 'dghmnqu'), (36, 52)),
    }
    display = {
        'ix': (56, 68), 'xi': (16, 28),
        **stems, 'xl': (36, 52),
        # Match the n stem despite the extra display bearing on p.
        'xp': (46, 62),
        # The t crossbar limits the adjustment at both cuts.
        'xt': (30, 30), 'kn': (40, 40), 'dv': (26, 32), 'ly': (36, 42),
    }
    for pair in {**text, **display}:
        terms = []
        for family, (flat, cut) in ((profile, text.get(pair, (0, 0))),
                                   (display_profile, display.get(pair, (0, 0)))):
            if not (flat or cut):
                continue
            for zone, sign in family():
                terms.append((zone, -4 * cut * sign))
                if flat != cut:
                    terms.append((dict(zone, TCUT=(-1, -1, 0)), 4 * (cut - flat) * sign))
        yield pair, terms


def x_spacing():
    # Additional tightening on the 2,000-unit grid. Rows give the square
    # and full cuts at Regular, Bold and Black. Light follows Regular.
    # Preserve the tips of the square Black diagonals and leave half
    # the adjustment at the smallest optical master.
    rows = (
        (('WX', 'XW'), (36, 22, 0), (52, 52, 40)),
        (('VX', 'XV'), (44, 28, 8), (64, 64, 48)),
        (('XX',),      (52, 32, 8), (72, 72, 56)),
        (('IX',),      (26, 22, 10), (36, 36, 28)),
        (('XI', 'XL'), (24, 20, 8), (32, 32, 24)),
        (('wx', 'xw'), (32, 16, 0), (44, 40, 28)),
        (('vx', 'xv'), (38, 18, 0), (52, 46, 36)),
        (('xx',),      (44, 22, 0), (60, 52, 40)),
        (('nx', 'ux'), (30, 24, 12), (40, 34, 26)),
        (('yx',),      (16, 10, 0), (24, 20, 12)),
        (('Xy',),      (66, 52, 38), (80, 68, 56)),
        (('Xb',),      (24, 18, 8), (34, 30, 22)),
    )
    pairs = {}
    for names, flat, cut in rows:
        corners = tuple(tuple(-scale * v for v in values)
                        for scale in (4, 2) for values in (flat, cut))
        for pair in names:
            pairs[pair] = corners
    yield from optical_pairs(pairs=pairs)


def small_ff():
    # Keep a sliver of paper between the two crossbars in small text.
    # Normalised opsz anchors at 10, 14, 16 and 20 CSS pixels. The
    # original spacing returns at SemiBold and in the display drawing.
    small, body, end = -9830/16384, -6553/16384, -1638/16384
    semibold = 5959/16384
    for size, units in (((-1, -1, small), 30), ((-1, small, body), 30),
                        ((small, body, end), 24)):
        yield {'opsz': size}, 4 * units
        for high in ((0, semibold, 1), (semibold, 1, 1)):
            yield {'opsz': size, 'wght': high}, -4 * units


def refine_pairs(f):
    # Run after marks96 has composed the full alphabet, so even late
    # additions such as Ǎ and Ǩ share these pairs and their alternates.
    groups={}
    forms = variants(f)
    for c,names in forms.items():
        if c=='į':continue  # the ogonek approaches the lower arm of x or k
        base='i' if c=='ı' else unicodedata.normalize('NFD',c)[0]
        groups.setdefault(base,[]).extend(sorted(set(names)))
        if base=='I':
            # Only ss14 substitutes these forms. Leave the default I alone.
            groups.setdefault('I.beam',[]).extend(names[1:])
    extra={}
    for (a,b),terms in capital_and_x_pairs(italic=bool(f['head'].macStyle & 2)):
        for key in product(groups[a],groups[b]):
            extra[key]=terms
    for (a, b), terms in diagonal_spacing():
        for key in product(sorted(set(groups[a])), sorted(set(groups[b]))):
            # xi already has a default advance. Combine the two constants
            # because a positioning record can only store one base value.
            combined = extra.get(key, []) + terms
            base = sum(value for zone, value in combined if not zone)
            extra[key] = [({}, base)] + [(zone, value) for zone, value in combined if zone]
    add_lookup(f,extra)

    # Keep these adjustments additive to the existing text fit of xx,
    # nx and ux. The ogonek of capital Į nearly meets X in square Black.
    x_pairs = {}
    for (a, b), terms in x_spacing():
        left, right = set(groups[a]), set(groups[b])
        if (a, b) == ('X', 'I'):
            right.difference_update(forms['Į'])
        for key in product(sorted(left), sorted(right)):
            x_pairs[key] = terms
    add_lookup(f, x_pairs)

    # Keep the new size peaks in a separate lookup. Sharing a variation
    # grid would re-round existing pairs even outside this size range.
    adjustments = {}
    # The open underside of r faces a double-storey a only in upright.
    # Italic a already fits r like o. Share ks and yi across styles.
    reading = {'ks': 40, 'yi': 30}
    if not f['post'].italicAngle:
        reading['ra'] = 22
    for (a, b), units in reading.items():
        terms = [(region, -4 * units * sign) for region, sign in reading_profile()]
        for key in product(sorted(set(groups[a])), sorted(set(groups[b]))):
            adjustments[key] = terms
    add_lookup(f, adjustments)
    # Isolate these knots so other positioning rows retain their rounding.
    lower_f = f.getBestCmap()[ord('f')]
    add_lookup(f, {(lower_f, lower_f): list(small_ff())})


def apply(f):
    # Build after the individual substitutions so Bridge T and Keel are included.
    forms=variants(f)
    def glyphs(letter,first,include_i_marks=False):
        for c,names in forms.items():
            base=unicodedata.normalize('NFD',c)[0]
            if c=='ı':base='i'
            if base!=letter:continue
            if first and (c in 'ďľť' or (base=='I' and c!='I')):continue
            if not first and c=='ř':continue
            if not first and base=='i' and c not in ('i','ı'):
                # The ogonek can approach the lower right arm of x.
                if not include_i_marks or c=='į':continue
            yield from sorted(set(names))
    plans={}
    for pair,(left,right) in display_pairs(bool(f['head'].macStyle & 2)).items():
        a,b=pair
        for ga in glyphs(a,True):
            for gb in glyphs(b,False):
                lo,hi=left,right
                if a=='I' and ga!=forms[a][0]:
                    # The horizontal beams project towards the apostrophe.
                    lo,hi=-320,-192
                base=hi-BEARINGS.get(a,0)
                terms=[]
                for region,sign in display_profile():
                    terms.append((region,base*sign))
                    if lo!=hi:terms.append((dict(region,TCUT=(-1,-1,0)),(lo-hi)*sign))
                plans[ga,gb]=terms
    add_lookup(f,plans)

    # Give the narrowest text sizes their own delta. This region peaks at
    # 7.5pt, reaches zero at 10.5pt and follows the existing weight taper.
    small=[(support,sign) for support,sign in profile() if support['opsz'][1]==-1]
    tiny={}
    for (a,b),change in TINY.items():
        for ga in glyphs(a,True):
            for gb in glyphs(b,False):
                tiny[ga,gb]=[(support,sign*change) for support,sign in small]
    for (a,b),terms in optical_pairs(bool(f['head'].macStyle & 2)):
        for ga in glyphs(a,True):
            for gb in glyphs(b,False,include_i_marks=(a,b)==('x','i')):
                # A decomposed accent may substitute dotless i after V.
                # Leave space for the mark under the projecting diagonal.
                if (a,b)==('V','i') and gb!=forms['i'][0]:continue
                tiny[ga,gb]=terms
    # Pr is 28 production units closer throughout the family. The bowl
    # clears the caron here, so include ř as well as ŕ and ŗ.
    for c in 'rŕŗř':
        tiny[forms['P'][0],forms[c][0]]=[({},-112)]
    add_lookup(f,tiny)
