"""Approved Study 65 and 66 kerning deltas, in 1/1000 em.

Pairs are defined by their facing shapes. They are copied to the drawing
alternates before the family-specific character mapping is applied.
"""
# Study 66, in thousandths of an em.
t_stems=[('th','other',12),('tb','football',12),('tl','outlook',12)]

# Study 65.
examples=[
 ('YN','TYNE',-18),('GA','GATESHEAD',-36),('AT','GATESHEAD',-24),
 ('AY','QUAYSIDE',-26),('AV','AVENUE',-20),('KI','KITE',-24),
 ('KN','KNOT',-26),('YL','SKYLINE',-16),('YP','TYPE',-16),
 ('ZO','HORIZON',-24),('SY','SYSTEM',-12),('UT','SOUTH',8),
 ('.”','“Goodbye.”',-56),(',”','“Hello,”',-52),('.’','‘Go.’',-52),
 ('P.','STOP.',-42),('F.','OFF.',-26),('L-','L-shaped',-50),
 ('T-','T-shirt',-24),('X-','X-ray',-22),('’s','Tyne’s',-16),
 ('7/','17/04',-42),('7.','£777.77',-28),('7,','17,000',-28),
 ('7:','07:24',-20),('7–','17–21',-20),('–7','4–7',-20),
 ('Ty','Tyne',-32),('Tr','Train',-36),('To','Tower',-30),('Ky','Kyle',-74),
 ('Ke','Keel',-26),('Ev','Ever',-36),('pj','flapjack',-54),('st','station',-12),
 ('ky','skyline',-22),
]

def apply(pairs, angle, edition):
    for key, word, amount in examples:
        if key == 'ky':
            # The ends in Black almost meet at zero degrees.
            amount *= angle/28
        elif edition == 'Bridge' and key in ('Ty', 'Tr'):
            # Wait until the Crown tips have lifted beyond the x-height.
            amount *= max(0, (angle-21)/7)
        # Round the change independently so a fractional Crown base value
        # cannot shift a master by an extra eighth of a thousandth.
        amount = round(amount * 8) / 8
        pair=tuple(key)
        pairs[pair]=pairs.get(pair,0)+amount
