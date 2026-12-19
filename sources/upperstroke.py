"""Optical-size master for the capitals of Tynecut, 10 CSS px.

Point ranges are inclusive, for the quadratic contours emitted by Tynecut.master
after edition swaps. Work in its 8000-unit design grid, retaining all on/off
curve flags and the order of every point. Only inside edges move on closed
bowls. Horizontal cuts follow the original sloping lines as the bar narrows.
"""
from math import asin, cos, hypot, pi, sin, sqrt

def adjust(c, glyph, weight, angle, edition):
    base=c[0]
    if base not in "ABCDEFGHIJKLOPQRSTUXZ":
        return
    points=glyph.coordinates
    x,y=zip(*points)
    count=len(x)

    def offset(start,end,dy):
        # A straight edge or a whole arched crossbar translates as a unit.
        delta=round(dy)
        for i in range(start,end+1):
            points[i]=(x[i],y[i]+delta)

    def stretch(start,end,low,high,down,up):
        # Affine change of the inside of a counter. Transforming the Bézier
        # handles with their endpoints preserves all tangent connections.
        span=high-low
        for i in range(start,end+1):
            dy=((y[i]-low)*up-(high-y[i])*down)/span
            points[i]=(x[i],y[i]+round(dy))

    def terminal(pole,end,delta,slope,at_tip=0):
        # Match the counter's vertical scale at its pole and fade to
        # the terminal position without a step in curvature at the join.
        span=y[end]-y[pole]
        for i in range(min(pole,end),max(pole,end)+1):
            t=(y[i]-y[pole])/span
            dy=delta+t*slope*span+t*t*(at_tip-delta-slope*span)
            points[i]=(x[i],y[i]+round(dy))

    def project(i,j):
        # Intersect the newly positioned bar with an old mitre or diagonal.
        yy=points[i][1]
        xx=x[i]+round((yy-y[i])*(x[j]-x[i])/(y[j]-y[i]))
        points[i]=(xx,yy)

    def ease(start,end,a,b):
        # Gradually merge a correction into an unchanged portion of the
        # outline. The controls nearest either endpoint keep its tangent.
        for i in range(start,end+1):
            t=max(0,min(1,(i-start-1)/(end-start-2)))
            dy=a+(b-a)*.5*(1-cos(pi*t))
            points[i]=(x[i],y[i]+round(dy))

    def middle(top,bottom):
        d=(y[top[0]]-y[bottom[0]])*.05
        offset(*top,-d)
        offset(*bottom,d)

    if base=='A':
        if count==49: # Span, including the continuous lower arch
            d=(y[36]-y[13])*.05
            # Keep both leg tangencies fixed, opening only the crown.
            ease(5,13,0,d)
            ease(13,21,d,0)
            offset(24,48,-d)
            project(24,23)
            project(48,23)
            # Widen the upper arc continuously out to its new junctions.
            for i in range(25,48):
                a,b=points[24][0],points[48][0]
                points[i]=(a+round((x[i]-x[24])*(b-a)/(x[48]-x[24])),points[i][1])
        else:
            assert count==11
            middle((8,9),(5,6))
            for i,j in [(8,10),(9,10),(5,4),(6,7)]:
                project(i,j)
    elif base=='B':
        # The spine divides the thinning between both counters.
        d=.05*(y[51]-y[104])
        stretch(51,77,y[51],y[77],d,.1*(y[1]-y[77]))
        stretch(78,104,y[78],y[104],.1*(y[78]-y[0]),d)
    elif base=='C':
        down=(y[73]-y[0])*.1
        up=(y[24]-y[49])*.1
        slope=(down+up)/(y[49]-y[73])
        terminal(49,37,up,slope)
        stretch(49,73,y[73],y[49],down,up)
        terminal(73,85,-down,slope)
    elif base=='D':
        stretch(27,53,y[27],y[53],.1*(y[27]-y[0]),.1*(y[1]-y[53]))
    elif base in 'EF':
        offset(3,4,.1*(y[2]-y[3]))
        middle((5,6),(7,8))
        project(3,2)
        project(6,7)
        project(7,6)
        if base=='E':
            offset(9,10,-.1*(y[10]-y[11]))
            project(10,11)
    elif base=='G':
        up=.1*(y[19]-y[44])
        down=.1*(y[68]-y[0])
        bar=.05*(y[82]-y[81])
        slope=(down+up)/(y[44]-y[68])
        terminal(44,32,up,slope)
        stretch(44,68,y[68],y[44],down,up)
        terminal(68,80,-down,slope,bar)
        offset(81,81,bar)
        offset(82,83,-bar)
        project(81,82)
        project(82,81)
    elif base=='H':
        if count==58: # Camber
            d=.05*(y[15]-y[44])
            offset(3,27,-d)
            offset(32,56,d)
        else:
            assert count==12
            middle((3,4),(9,10))
    elif base=='I' and count==12: # Beam
        d=.1*(y[1]-y[0])
        offset(1,2,-d)
        offset(9,10,-d)
        offset(3,4,d)
        offset(7,8,d)
        for i,j in ((1,0),(10,11),(4,5),(7,6)):
            project(i,j)
    elif base in 'JU':
        stretch(15,39,y[27],y[15],.1*(y[27]-y[0]),0)
    elif base=='K' and count==13: # Keel
        middle((3,4),(10,11))
        project(4,5)
        project(10,9)
    elif base=='L':
        offset(3,4,-.1*(y[4]-y[5]))
        project(4,5)
    elif base=='O':
        stretch(49,97,y[49],y[73],.1*(y[49]-y[0]),.1*(y[24]-y[73]))
    elif base=='P':
        stretch(29,55,y[29],y[55],.1*(y[29]-y[27]),.1*(y[1]-y[55]))
    elif base=='Q':
        # The inner end of Q's diagonal moves as a rigid unit with the
        # lower bowl. Blend back to the right-side extremum.
        down=.1*(y[64]-y[0])
        up=.1*(y[24]-y[103])
        offset(64,79,-down)
        stretch(79,91,y[79],y[91],down,0)
        stretch(91,127,y[127],y[103],down,up)
    elif base=='R':
        stretch(32,58,y[32],y[58],.1*(y[32]-y[30]),.1*(y[1]-y[58]))
    elif base=='S':
        # Both counters open toward the outside; the middle of the spine
        # lightens symmetrically, easing to zero at either vertical tangent.
        down=.1*(y[25]-y[0])
        up=.1*(y[73]-y[98])
        waist=.05*(y[122]-y[49])
        stretch(13,25,y[25],y[13],down,0)
        stretch(25,37,y[25],y[37],down,0)
        ease(37,49,0,waist)
        ease(49,61,waist,0)
        stretch(86,98,y[86],y[98],0,up)
        stretch(98,110,y[110],y[98],0,up)
        ease(110,122,0,-waist)
        ease(122,134,-waist,0)
        import insideS72
        insideS72.adjust(points, weight, text=True)
    elif base=='T':
        if count==26: # Crown
            # Retain the concentric arcs of Crown T. Reconstruct the
            # centre from the outer tip and apex. Intersect each mitre
            # with the enlarged inner circle, then reconstruct the four
            # quadratic segments with implied, continuously tangent joins.
            cx=x[12]
            rise=y[12]-y[7]
            outer_r=((cx-x[7])**2+rise**2)/(2*rise)
            cy=y[12]-outer_r
            radius=outer_r-.9*(x[23]-x[1])
            for root,tip,rim,sign in ((1,6,7,1),(23,18,17,-1)):
                dx,dy=x[tip]-x[rim],y[tip]-y[rim]
                length=hypot(dx,dy)
                ux,uy=dx/length,dy/length
                proj=(cx-x[rim])*ux+(cy-y[rim])*uy
                travel=proj-sqrt(proj**2-outer_r**2+radius**2)
                points[tip]=(round(x[rim]+travel*ux),round(y[rim]+travel*uy))
                points[root]=(x[root],round(cy+sqrt(radius**2-(x[root]-cx)**2)))
                start=asin((x[root]-cx)/radius)
                finish=asin((x[rim]+travel*ux-cx)/radius)
                step=(finish-start)/4
                control=radius/cos(step/2)
                for j in range(4):
                    theta=start+(j+.5)*step
                    points[root+(j+1)*sign]=(round(cx+control*sin(theta)),
                                             round(cy+control*cos(theta)))
        else:
            assert count==8
            d=.1*(y[3]-y[2])
            offset(1,2,d)
            offset(5,6,d)
            project(2,3)
            project(5,4)
    elif base=='X' and count==14: # Truss
        middle((4,5),(11,12))
        for i,j in ((4,3),(5,6),(11,10),(12,13)):
            project(i,j)
    elif base=='Z':
        offset(2,3,.1*(y[4]-y[3]))
        offset(7,8,-.1*(y[8]-y[9]))
        for i,j in ((2,1),(3,4),(7,6),(8,9)):
            project(i,j)
