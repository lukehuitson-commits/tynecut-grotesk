"""Localised thinning in the exposed curves of the six capital letters.

Indices follow the original drawing paths. Values are in thousandths of an
em, in the order Light, Regular, Bold, Black. The two waist joins of B and
the bowl-leg join of R are left alone.
"""


# (letter, segment) -> maximum inward shift on the outside edge
depths = {
    ('B',1): (6.0,6.,6.3,6.6),
    ('B',4): (9.5,9.5,9.7,10.1),
    ('D',1): (7.,7.,7.,7.),
    ('D',2): (7.,7.,7.,7.),
    ('J',0): (7.8,7.5,7.8,8.),
    ('J',9): (7.8,7.7,7.8,8.),
    ('P',3): (6.6,6.6,6.7,6.7),
    ('P',4): (5.9,5.9,6.,6.),
    ('R',7): (3.9,3.8,3.8,3.9),
    ('U',0): (4.1,4.,4.1,4.1),
    ('U',9): (4.1,4.,4.1,4.1),
}

def correct(c,j,i,w,t,ctrl,z):
    if j or (c,i) not in depths or t==0 or t==1:
        return z
    depth=depths[c,i][w//200-1]
    # The original outer curves of these glyphs run counter-clockwise.
    # Translate along the inward normal. Zero displacement and zero first
    # derivative at both ends keep the original joins and tangents intact.
    a=ctrl[1]-ctrl[0]
    b=ctrl[-1]-ctrl[-2]
    if len(ctrl)==4:
        direction=(1-t)**2*a+2*t*(1-t)*(ctrl[2]-ctrl[1])+t*t*b
    else:
        direction=(1-t)*a+t*b
    if c=="B" and i==4: depth*=1+0.61*(1-2*t)+0.72*(1-2*t)**2
    if c=="R" and i==7: depth*=1+0.35*(1-2*t)
    if c=="P" and i==4: depth*=1+0.13*(1-2*t)
    return z + 1j*direction/abs(direction)*depth*16*t*t*(1-t)**2
