#!/usr/bin/env python3
"""Shape Tynecut's stacked accents in HarfBuzz. Usage: python3 stack92.py Fonts

Requires hb-shape and fontTools. Each test is shaped as a complete line.
We check shaped ink bounding boxes at the requested instance (including
mark attachment coordinates), independently of the font build's anchors.
"""
from collections import Counter,defaultdict
from itertools import product
from functools import lru_cache
from pathlib import Path
from math import tan,radians
from fontTools.ttLib import TTFont
import argparse,subprocess,json,unicodedata as ud,sys,tempfile

def nfd(t):return ud.normalize('NFD',t)
def nfc(t):return ud.normalize('NFC',t)
def opts():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--web',action='store_true',help='Shape decompressed WOFF2s instead (requires Brotli)')
    p.add_argument('--quick',action='store_true',help='Regular and Black only')
    p.add_argument('--all',action='store_true',help='All optical stops and mitre midpoints')
    p.add_argument('--features',default='',help='Extra OpenType tags for hb-shape')
    p.add_argument('--detail',type=int,default=3)
    return p.parse_args()

def cases(font):
    chars={chr(c) for c in font.getBestCmap()}
    above=sorted(c for c in chars if ud.combining(c)==230)
    below=sorted(c for c in chars if ud.combining(c) in [220,202])
    assert len(above)==11 and len(below)==3
    # All multiply accented Unicode Latin letters producible using the
    # available combining characters, including those without a cmap entry.
    latin=sorted(c for c in map(chr,range(0x2500)) if len(nfd(c))>2
                 and ud.name(c,'').startswith('LATIN') and set(nfd(c))<=chars)
    assert len(latin)>=72
    single=sorted(c for c in map(chr,range(0x2500)) if len(nfd(c))==2
                  and ud.name(c,'').startswith('LATIN') and set(nfd(c))<=chars)
    pre=sorted(c for c in chars if len(nfd(c))==2 and ud.category(c).startswith('L'))
    groups={}
    def add(group,seq): groups.update((s,group) for s in seq)
    add('upper',(''.join(p) for p in product('xX',above,above)))
    add('lower',(''.join(p) for p in product('xX',below,below)))
    add('mixed',(''.join(p) for p in product('xX',below,above)))
    add('mixed stacks',(''.join(p) for p in product('xX',below,above,above)))
    add('precomposed',(c+d for c,d in product(pre,above)))
    add('explicit dots',('i\u0307\u0301','j\u0307\u0300','į\u0307\u0303','j\u0300','j\u0304','i\u030a'))
    add('deep',('x\u0304\u0301\u0307','X\u0304\u0301\u0307','x\u0328\u0326\u0304\u0307','ḉ\u0304','Å\u0301\u0304'))
    add('Unicode doubles',latin)
    add('Unicode singles',single)
    phrases=['TǭT YḝY Tȳ Tṙ Tṽ Tẽ Tẑ Tǐ Jǰ', 'Tęsknię za Łodzią', 'Þór Guðrún Ħamrun', 'Đắk Lắk', 'Tiếng nói',
             'nǚ lǜ lǘ lǚ', 'Ǟǟ Ǡǡ Ǭǭ Ǻǻ Ȫȫ Ȭȭ Ȱȱ', 'Į\u0307\u0301 i\u0307\u0303 j\u0307\u0300',
             'Ǘǘ Ǚǚ Ǜǜ Ḉḉ Ḕḕ Ḗḗ Ḝḝ Ḯḯ', 'Ắ Ẫ Ế Ố ấ ẽ ễ ỗ']
    for line in phrases: assert set(nfd(line))<=chars,line
    lines=set(groups)|set(phrases)|{'i','j','į','i\u0326','j\u0326'}
    lines.update(x for s in list(lines) for x in (nfc(s),nfd(s)))
    lines.update('x'+a for a in above+below)
    lines.update('X'+a for a in above+below)
    return groups,sorted(lines),latin

def shape(path,lines,loc,features=''):
    args=['hb-shape','--no-clusters','-O','json','--show-extents','--variations='+loc]
    if features:args.append('--features='+features)
    text=subprocess.check_output(args+[str(path)],input='\n'.join(lines)+'\n',encoding='utf8')
    data=text.splitlines()
    assert len(lines)==len(data),(len(lines),len(data))
    return dict(zip(lines,map(json.loads,data)))

def ink_comparator(font,coords):
    # HarfBuzz can legally use a precomposed base for only one form of
    # Ǭ, ǭ, Ḝ and ḝ. Compare individual outlines at absolute positions
    # after expanding composite glyphs using the actual variable instance.
    glyphset=font.getGlyphSet(location=coords)
    @lru_cache(None)
    def expand(name):
        if not font['glyf'][name].isComposite():return [(name,0,0)]
        glyph=glyphset[name]._getGlyphInstance()
        parts=[]
        for component in glyph.components:
            assert not hasattr(component,'transform')
            parts.extend((n,dx+component.x,dy+component.y)
                         for n,dx,dy in expand(component.glyphName))
        return parts
    def draw(glyphs):
        pen=0
        leaves=[]
        for g in glyphs:
            leaves.extend((n,pen+g['dx']+x,g['dy']+y) for n,x,y in expand(g['g']))
            pen+=g['ax']
        return pen,sorted(leaves)
    def discrepancy(a,b):
        ax,aa=draw(a);bx,bb=draw(b)
        if ax!=bx or [p[0] for p in aa]!=[p[0] for p in bb]:
            return float('inf'), 'advance or glyph count'
        return max((max(abs(x1-x2),abs(y1-y2)),n,x1,y1,x2,y2)
                   for (n,x1,y1),(_,x2,y2) in zip(aa,bb))
    return discrepancy

def run(path,args):
    font=TTFont(path)
    chars=font.getBestCmap()
    marks={g:chr(c) for c,g in chars.items() if ud.combining(chr(c))}
    above={g for g,c in marks.items() if ud.combining(c)==230}
    lean=tan(radians(-font['post'].italicAngle))
    upm=font['head'].unitsPerEm
    axes={a.axisTag:a for a in font['fvar'].axes}
    cut='TCUT' if 'TCUT' in axes else 'SHRP'
    groups,lines,latin=cases(font)
    problems=Counter(); detail=defaultdict(list);counts=Counter();minima={};maxima={}
    def issue(kind,s,info=''):
        problems[kind]+=1
        if len(detail[kind])<args.detail:detail[kind].append((loc,s,info))
    def low(kind,gap,s):
        if kind not in minima or gap<minima[kind][0]:minima[kind]=(gap,s,loc)
    def high(kind,gap,s):
        if kind not in maxima or gap>maxima[kind][0]:maxima[kind]=(gap,s,loc)
    weights=[300,400,500,600,700,800,900]
    sizes=[7.5,15]
    ends=[0,axes[cut].maxValue]
    if args.all:
        sizes=[7.5,8.25,9,9.75,10.5,12,13.5,15]
        ends.insert(1,axes[cut].maxValue/2)
    locations=list(product(weights,sizes,ends))
    if args.quick:locations=[(400,15,ends[-1]),(900,7.5,ends[-1])]
    for w,o,t in locations:
        loc='wght=%s,opsz=%s,%s=%s'%(w,o,cut,t)
        results=shape(path,lines,loc,args.features)
        compare=ink_comparator(font,{'wght':w,'opsz':o,cut:t})
        for s,glyphs in results.items():
            counts['lines']+=1
            if not glyphs or any(g['g'] in ('.notdef','gid0') for g in glyphs):
                issue('missing',s);continue
            if nfd(s)!=s:
                counts['normalisation']+=1
                if glyphs!=results[nfd(s)]:
                    diff=compare(glyphs,results[nfd(s)])
                    high('canonical position difference',diff[0],s)
                    if diff[0]>3:issue('canonical mismatch',s,diff)
            if s in ('i','j','į','i\u0326','j\u0326') and glyphs[0]['g']!=chars[ord(s[0])]:
                issue('lost dot',s)
            if s not in groups:continue
            group=groups[s]
            counts[group]+=1
            base=glyphs[0]
            tallest=base['yb']+base['dy']
            lowest=tallest+base['h']
            last_top=None; seen_bottom=False
            if group in ['upper','lower','mixed','mixed stacks'] and len(glyphs)!=len(s):
                issue('missing stack members',s)
            for g in glyphs[1:]:
                if g['ax']!=0 or g['ay']!=0:issue('spacing mark',s)
                name=g['g']
                if name in marks:is_top=name in above
                else:is_top=g['dy']>upm*.35
                hi=g['yb']+g['dy'];lo=hi+g['h']
                if is_top:
                    gap=lo-tallest
                    kind='upper stack' if last_top is not None else 'base to upper mark'
                    if group=='Unicode doubles':low('Unicode clearance',gap,s)
                    low(kind,gap,s)
                    if gap<=0:issue('overlap '+kind,s,gap)
                    anchor=base['ax']+g['dx']-lean*g['dy']
                    if last_top is not None:
                        delta=abs(anchor-last_top)
                        high('upper stack axis drift',round(delta,1),s)
                        if delta>upm*.03:issue('misaligned upper stack',s,round(delta,1))
                    if s[0] in 'xX':
                        delta=abs(anchor-base['ax']/2)
                        high('xX offset vs advance midpoint',round(delta,1),s)
                        if delta>upm*.05:issue('xX anchor offset',s,round(delta,1))
                    last_top=anchor
                    tallest=max(hi,tallest)
                else:
                    if seen_bottom:
                        gap=lowest-hi
                        low('lower stack',gap,s)
                        if gap<=0:issue('overlap lower stack',s,gap)
                    seen_bottom=True
                    lowest=min(lo,lowest)
            # A lower mark must never displace a mark above the same base.
            if group=='mixed stacks':
                ref=results[s[0]+s[2:]]
                if glyphs[0]!=ref[0] or glyphs[2:]!=ref[1:]:issue('mixed upper changed',s)
                ref=results[s[:2]]
                if glyphs[:2]!=ref:issue('mixed lower changed',s)
            if (group=='explicit dots' or s in 'ǐǰ') and base['g'] in {chars[ord(x)] for x in 'ijį'} and len(glyphs)>1:
                issue('retained dot',s)
            if s in latin:
                high('Unicode doubles highest y',tallest,s)
                low('Unicode doubles lowest y',lowest,s)
    print(path.name, len(locations),'instances',len(latin),'Unicode doubles',dict(counts))
    for k,v in minima.items():print('  min',k,v)
    for k,v in maxima.items():print('  max',k,v)
    for k,n in problems.items():print('  FAIL',k,n,*detail[k])
    print('  PASS' if not problems else '  FAIL',flush=True)
    return not problems

def main():
    args=opts()
    ext='*.woff2' if args.web else '*.ttf'
    paths=sorted(args.folder.glob(ext)) if args.folder.is_dir() else [args.folder]
    assert paths, 'No input fonts found'
    results=[]
    with tempfile.TemporaryDirectory() as temp:
        for path in paths:
            if path.suffix.lower()=='.woff2':
                print('Testing decompressed',path.name)
                with TTFont(path) as font:
                    font.flavor=None
                    path=Path(temp)/path.with_suffix('.ttf').name
                    font.save(path)
            results.append(run(path,args))
    return all(results)

if __name__=='__main__':sys.exit(0 if main() else 1)
