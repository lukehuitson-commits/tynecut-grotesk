"""Keel K carries its diagonals on a short brace."""
from math import hypot
alternates=[('K.strut','uni004B.strut','Keel',606,[0,4,7,11])]
holes=set()
extra_cuts={}

def design(c,w):
    i=w//200-1
    t=(70.8,100.4,130.,159.6)[i]
    inset=65-t/2
    top=700-inset
    if c=='K.strut':
        # A short level beam links both braces to the upright. Solve each
        # diagonal from a perpendicular stroke width and the outer tip.
        a=inset+9
        b=a+t
        centre=352
        lo=centre-.46*t
        hi=centre+.46*t
        knee=(241,238,231,226)[i]
        bottomX=(535,562,588,614)[i]
        topX=bottomX-17
        def brace(end,rise,weight):
            slope=.65
            for _ in range(18):
                slope=(end-knee-weight*hypot(1,slope))/rise
            return knee+slope*rise,slope
        lower,m=brace(bottomX,lo-inset,t*.987)
        upper,n=brace(topX,top-hi,t*.962)
        y=(bottomX-topX+n*top+m*inset)/(m+n)
        x=bottomX-m*(y-inset)
        return (f'M{a} {inset} H{b} V{lo} H{knee} L{lower} {inset} H{bottomX} L{x} {y} L{topX} {top} H{upper} L{knee} {hi} H{b} V{top} H{a}Z',)
    raise KeyError(c)
