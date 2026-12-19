"""Test encoded GF Latin Core coverage and native outlines on every family face."""
from itertools import product
from math import atan2,degrees
from fontTools.varLib.models import supportScalar
from terminal90 import CORNERS
from shoulder90 import SIDES
from verify79 import require

# https://github.com/googlefonts/glyphsets/blob/main/data/results/nam/GF_Latin_Core.nam
# Encoded set archived with this study, so the build can be verified offline.
RANGES="""
0020-007E 00A0-00A3 00A5 00A7-00AB 00AE-00B0 00B4 00B6-00B8 00BA-00BB
00BF-0107 010A-0113 0116-011B 011E-0123 0126-0127 012A-012B 012E-0131
0136-0137 0139-013E 0141-0148 0150-0155 0158-015B 015E-0161 0164-0165
016A-016B 016E-017E 0218-021B 0237 02C6-02C7 02D8-02DD 0300-0304
0306-0308 030A-030C 0326-0328 1E80-1E85 1E9E 1EF2-1EF3 2013-2014
2018-201A 201C-201E 2022 2026 2039-203A 20AC 2122 2212
"""
CORE=set()
for row in RANGES.split():
    seq=[int(cp,16) for cp in row.split('-')]
    CORE.update(range(seq[0],seq[-1]+1))
ADDED='ÐðÞþĐđĦħ¡¿«»‹›‚„¢¥×÷−§¶°©®™ªº¨¯´¸ˆˇ˘˙˚˛˜˝'
def check(f):
    cmap=f.getBestCmap()
    require(len(CORE)==319 and len(set(ADDED))==41,'bad coverage fixture')
    require(len(cmap)>=359 and CORE<=set(cmap),'GF Latin Core omissions',CORE-set(cmap))
    for cp in CORE:
        n=cmap[cp]
        require(f.getGlyphID(n)>0,'missing glyph',cp)
        if cp not in (32,160):
            require(f['glyf'][n].numberOfContours!=0,'blank glyph',cp)
    require(len({cmap[ord(c)] for c in ADDED})==41,'unexpected alias')
    for w,o,a in product((300,400,500,600,700,800,900),(7.5,10.5,15),(0,14,28)):
        gs=f.getGlyphSet(location=dict(wght=w,TCUT=a,opsz=o))
        for c in ADDED:
            n=cmap[ord(c)]
            g=gs[n]._getGlyphInstance()
            g.recalcBounds(f['glyf'])
            require(g.numberOfContours>0 and g.xMin<g.xMax and -f['OS/2'].usWinDescent<=g.yMin<g.yMax<=f['OS/2'].usWinAscent,c,'bounds',w,a,o)
            delta=sum(t.coordinates[-3][0]*supportScalar(gs.location,t.axes) for t in f['gvar'].variations[n])
            require(gs[n].width>0 and abs(gs[n].width-f['hmtx'][n][0]-delta)<1.1,c,'advance width',w,a,o)
        for c in '«»‹›':
            n=cmap[ord(c)]
            p=gs[n]._getGlyphInstance().coordinates
            require(len(p)==(12 if c in '«»' else 6),c,'contour length')
            for j in range(0,len(p),6):
                tip,upper,_,inside,_,lower=p[j:j+6]
                sign=1 if c in '«‹' else -1
                require(tip[1]==inside[1]==2032 and (upper[1]-tip[1])*(lower[1]-tip[1])<0,c,'centred vertex')
                require(all(sign*(vertex[0]-tip[0])>0 for vertex in (upper,lower,inside)),c,'pointed tip')
                for i in (j+1,j+4):
                    require(p[i+1][1]==p[i][1] and p[i+1][0]!=p[i][0],c,'flat end',w,o,a)
            require(all('TCUT' not in t.axes for t in f['gvar'].variations[n]),c,'unexpected mitre variation')
        for c,j in SIDES.items():
            p=gs[cmap[ord(c)]]._getGlyphInstance().coordinates
            def direction(i):
                return degrees(atan2(p[i][0]-p[i-1][0],p[i-1][1]-p[i][1]))
            require(abs(direction(j)-direction(j+1))<.16,c,'shoulder tangent',w,o,a)
            if not f['post'].italicAngle:
                require(abs(p[j-1][0]-p[j][0])<1e-6,c,'vertical handle')
            require(all(abs(direction(i)-direction(i+1))<1e-6 for i in range(j-10,j,2)),c,'internal tangent')
            require(all(direction(i)>direction(i+2) for i in range(j-11,j-1,2)),c,'shoulder curvature')
        if w!=900:continue
        for c,j in CORNERS.items():
            p=gs[cmap[ord(c)]]._getGlyphInstance().coordinates
            require(p[j][1]==p[j+1][1] and p[j][0]<p[j+1][0],c,'terminal cut')
            h=[p[i] for i in range(j-11,j,2)]+[p[j]]
            theta=[degrees(atan2(y1-y,x1-x)) for (x,y),(x1,y1) in zip(h,h[1:])]
            require(45<=theta[-1]<=54 and all(s<t for s,t in zip(theta,theta[1:])),c,'tangents',theta)
