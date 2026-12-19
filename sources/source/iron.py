"""Rolled beam and paired braces. Dimensions in thousandths of an em."""
from math import hypot

alternates=[
    ('I.beam','uni0049.beam','Beam',382,[1,5,7,11]),
    ('X.truss','uni0058.truss','Truss',650,[0,4,7,11]),
]
holes=set()
extra_cuts={}

def design(c,w):
    i=w//200-1
    t=(70.8,100.4,130.,159.6)[i]
    a=65-t/2
    b=700-a
    h=.92*t
    if c=='I.beam':
        # A single web, two flanges, square inside corners.
        l,r=a+8,374-a
        x,z=191-t/2,191+t/2
        return (f'M{l} {a} H{r} V{a+h} H{z} V{b-h} H{r} V{b} H{l} V{b-h} H{x} V{a+h} H{l}Z',)
    if c=='X.truss':
        # Four parallel-sided diagonals join a short horizontal chord.
        x=325
        joint=x-(41,42,43,44)[i]
        left=(54,38,20,4)[i]
        low=350-h/2
        d=(69,97,125,153)[i]
        m=.5
        for _ in range(20):
            m=(joint-left-d*hypot(1,m))/(low-a)
        foot=left+d*hypot(1,m)
        vertex=left+(350-a)*m
        return (f'M{left} {a} H{foot} L{joint} {low} H{650-joint} L{650-foot} {a} H{650-left} '
                f'L{650-vertex} 350 L{650-left} {b} H{650-foot} L{650-joint} {700-low} H{joint} '
                f'L{foot} {b} H{left} L{vertex} 350 Z',)
    raise KeyError(c)
