"""Inside turns of the uppercase Black S, on an 8000-unit em.

The two vertical tangents stay anchored at the original extrema. Values
are pairs of control offsets relative to those extrema, with the upper
one rotated 180 degrees. The two masters follow the same point order.
The optical master has taller openings and needs its own handle lengths.
"""
DISPLAY = {
    37:  [(-182,-270), (-60,-166), (0,-58), (0,53), (-50,151), (-156,241)],
    110: [(-150,-226), (-48,-138), (0,-48), (0,45), (-42,135), (-118,207)],
}
TEXT = {
    37:  [(-180,-343), (-62,-211), (0,-67), (0,58), (-46,156), (-156,264)],
    110: [(-148,-299), (-50,-185), (0,-61), (0,52), (-36,140), (-118,230)],
}

def adjust(z, weight, text=False):
    if weight != 900:
        return
    assert len(z) == 147
    for i, controls in (TEXT if text else DISPLAY).items():
        x, y = z[i]
        sign = 1 if i == 37 else -1
        for k, (dx, dy) in zip(range(-5,6,2),controls):
            z[i+k] = (x + sign*dx, y + sign*dy)
        assert z[i-1][0] == x == z[i+1][0]
        for k in (-6,-4,-2,2,4,6):
            # The upper return meets fixed odd-x handles at either end.
            # Choose the nearest grid points along those two tangents.
            if i == 110 and abs(k) == 6:
                anchors = ((-222,-349),(-189,278)) if text else ((-223,-263),(-189,246))
                dx,dy = anchors[int(k>0)]
                z[i+k] = (x - dx, y - dy)
                continue
            a,b = z[i+k-1], z[i+k+1]
            mid = tuple((u+v)/2 for u,v in zip(a,b))
            assert all(v == int(v) for v in mid)
            z[i+k] = mid
