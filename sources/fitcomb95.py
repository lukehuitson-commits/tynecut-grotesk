"""Fit the lower terminal arcs and the e shoulder on the 2,000-unit export grid.

The source uses six joined quadratics on each side of the cut. Exact
midpoints require equal parity on neighbouring off-curve coordinates.
Evaluate nearby integer handles against the original curve, keeping
the cut height, endpoint tangents and the sign of curvature.
"""
from functools import lru_cache
from itertools import product
import numpy as np
from terminal90 import CORNERS


def _curv(p):
    a = p[:,1::2] - p[:,:-1:2]
    b = p[:,2::2] - p[:,1::2]
    cross = a[:,:,0]*b[:,:,1] - a[:,:,1]*b[:,:,0]
    return .5*cross[:,:,None] / np.stack(((a*a).sum(2), (b*b).sum(2)), axis=2)**1.5


def _cost(z, p, inner, edge=None):
    src = _curv(p[None])[0]
    got = _curv(z)
    # Minimise changes to the signed curvature and the size of seams.
    rel = (got-src)/np.mean(abs(src))
    change = rel[:,:-1,1]-rel[:,1:,0]
    score = 2*(change**2).sum(1) + (rel**2).sum((1,2))
    score += .012*((z-p)**2).sum((1,2))
    # The inner tangent is a key part of the Black drawing.
    if inner:
        a = p[-1]-p[-2]
        b = z[:,-1]-z[:,-2]
        angle = np.degrees(np.arctan2(a[0]*b[:,1]-a[1]*b[:,0],
                                      a[0]*b[:,0]+a[1]*b[:,1]))
        score += 1.2*angle**2
    if edge is not None:
        # The shoulder meets a straight edge. Uprights end vertically,
        # italics follow the slant of that edge in the rounded drawing.
        b = z[:,-2]-z[:,-1]
        angle = np.degrees(np.arctan2(edge[0]*b[:,1]-edge[1]*b[:,0],
                                      edge[0]*b[:,0]+edge[1]*b[:,1]))
        score += 5*angle**2
    score[(got*(1 if inner else -1)<=0).any((1,2))] = np.inf
    return score


@lru_cache(maxsize=4096)
def _fit(key, inner, following=None):
    p = np.array(key).reshape(13,2)
    base = np.floor(p+.5)
    edge = None if following is None else base[-1]-np.floor(np.array(following)+.5)
    # Keep the horizontal handle at the floor or crown of its arc.
    lock = 0 if inner or following is not None else 5
    y_lock = int(base[0 if lock==0 else -1,1])
    best = np.inf
    for x_parity in (0,1):
        options = []
        for j,(x,y) in enumerate(p[1::2]):
            # At most two nearby grid positions in each dimension.
            xs = range(int(np.ceil((x-x_parity-1.55)/2))*2+x_parity,
                       int(np.floor(x+1.55))+1,2)
            ys = [y_lock] if j==lock else range(
                int(np.ceil((y-y_lock-1.55)/2))*2+y_lock,int(np.floor(y+1.55))+1,2)
            options.append(tuple(product(xs,ys)))
        # Adjust the inner cut corner in x only. Keep the outer tip fixed.
        ends = (range(int(np.ceil(p[-1,0]-1.25)),int(np.floor(p[-1,0]+1.25))+1)
                if inner else [int(base[-1,0])])
        grid = np.array(list(product(*options)),dtype=float)
        size = len(grid)
        z = np.broadcast_to(base,(size*len(ends),13,2)).copy()
        z[:,1::2] = np.tile(grid,(len(ends),1,1))
        z[:,2:-1:2] = (z[:,1:-2:2]+z[:,3::2])*.5
        z[:,-1,0] = np.repeat(ends,size)
        score = _cost(z,p,inner,edge)
        i = int(score.argmin())
        if score[i]<best:
            chosen = z[i].copy()
            best = score[i]
    if not np.isfinite(best):
        raise ValueError('No convex terminal fit')
    return chosen


def fit(letter, points):
    """Return rounded points in target units. Only the two arcs and right shoulder are refitted."""
    p = np.asarray(points,dtype=float)
    out = np.floor(p+.5)
    j = CORNERS[letter]
    for first,inner in ((j-12, True),(j+1,False)):
        seg = slice(first,first+13)
        # Identical local arc inputs give identical positions regardless of other contours.
        out[seg] = _fit(tuple(p[seg].round(8).ravel()), inner)
    # Six upper-right quadratics lead into the straight crossbar edge.
    shoulder = slice(j-38,j-25)
    out[shoulder] = _fit(tuple(p[shoulder].round(8).ravel()), False,
                         tuple(p[j-25].round(8)))
    out[j,1] = out[j+1,1] = np.floor(p[j,1]+.5)
    return out
