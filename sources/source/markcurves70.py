"""Tynecut 70 — local corrections to the existing £ and ? outlines.

The controls are expressed in the original 8,000 units per em. Positions
are relative to their own contour, so changes to proof bearings are safe.
"""
from fontTools.misc.roundTools import otRound

def _neck(z,i):
    # At the change of curvature use the common tangent through the two
    # existing handles. The nearest point retains the width of the neck.
    x,y=z[i]
    a,b=z[i-1]
    dx,dy=z[i+1][0]-a,z[i+1][1]-b
    t=((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy)
    z[i]=otRound(a+t*dx),otRound(b+t*dy)

def _turn(z,i,axis,move):
    # One vertical tangent at the shoulder or horizontal at the crown.
    # Place each adjoining on-curve point between its two controls so the
    # correction eases into the next segment without moving its far end.
    value=z[i][axis]+move
    for j in (i-1,i,i+1):
        p=list(z[j])
        p[axis]=value
        z[j]=tuple(p)
    for j in (i-2,i+2):
        z[j]=tuple(otRound((a+b)*.5) for a,b in zip(z[j-1],z[j+1]))

def adjust(c,z,w):
    """Adjust only the bowl and neck of ? and the inside crown of £."""
    if c=='?':
        _neck(z,45)
        _neck(z,118)
        # Spread the shoulder's change in direction across the approach.
        # Otherwise the Light would turn much faster just before its pole.
        if w in (300,400):
            for j,delta in zip((52,54,60),{300:(5,14,4),400:(2,6,2)}[w]):
                x,y=z[j]
                z[j]=x+delta,y
            for j in (51,53,61):
                z[j]=tuple(otRound((a+b)*.5) for a,b in zip(z[j-1],z[j+1]))
        _turn(z,57,0,{300:-7,400:-3,700:0,900:0}[w])
        if w in (300,400):
            _turn(z,69,1,{300:18,400:8}[w])
    elif c=='£' and w in (300,400):
        _turn(z,53,1,{300:15,400:7}[w])
