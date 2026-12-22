"""Proof release shaping against the full-precision fonts using native HarfBuzz.
Usage: python3 compare95.py FullPrecision Fonts [--all-pairs]
Requires fontTools, Brotli, NumPy and the HarfBuzz shared library.
The two fonts use the same 8,000-unit measurement scale so differences do
not include rounding advances to different output grids. Report the final
drift in 1/2000 em units. Run verify_tabular.py separately at native scale.
"""
import argparse
import ctypes as C
import ctypes.util
from io import BytesIO
from itertools import product
from pathlib import Path
import platform
import shutil
import unicodedata as ud

from fontTools.ttLib import TTFont
import numpy as np


WEIGHTS=(300,400,500,600,700,800,900)
LOCATIONS=list(product(WEIGHTS,(0,14,28),(7.5,8.25,9,9.75,10.5,11.25,12,13.5,14.25,15,15.75,16)))
LOCATIONS += [(350,3,8.25),(450,21,9.75),(553,13,10.125),(827,26,12.75)]
PAIRS=('Ty Ta Tc Te To Ts Tu Tr Tw Tv Th Tý Té Tõ Tŕ Tü Tà Tç '
       'AB AD AE AF AH AI AK AL AM AN AP AR Al Ál Aľ Ąļ At An In Le Wi Wh My Ev Ew Ey Fo '
       'Ga at te es sh he ea ad th tb tl ti to ty yn ne ig ge er MU UL LL LE ET '
       'AA AJ AS AU AX BA HA IA JA KA MA NA RA SA UA VA XA YA KE '
       'MÁ MÅ MĄ MǍ RT ŔT ŖT ŘT RŢ RŤ RȚ ŘŤ TR Rt rt '
       'TY KL VI KS TÝ ŤŸ ǨĹ ĶŁ VÎ VĮ VÏ ĶŚ ǨŠ '
       'EA ÉA EÁ ĘĄ ẼǍ ĶŸ ǨÝ GA GÁ GÅ ĜA ĞĀ ĠĂ ĢĄ ǦǍ AG '
       'ĄA ĄJ ĮA ǨǍ ĶÉ ǨẼ SÁ ŚA AĮ KU KR '
       'Vi iv vi Vı ıv ív ìv ïv Vï Pr Pŕ Pŗ Př Cu Cú Çu Čü '
       'ax áx ąx xi xı xí xï xį ix ıx íx ïx įx '
       'xs sx xš śx xl xľ xx xb xh xk xm xn xp xr xu dx gx hx mx nx qx ux lx rx tx xg '
       'xň xř xť xü ķņ ǩñ dv ďv ly lý ļÿ ľy '
       'WX XW VX XV XX IX XI XL wx xw vx xv yx Xy Xb ẂX XẂ ẃx xẃ XĮ ĮX XĹ ňx ųx ýx '
       'ks ķs ǩś kš kș ra rá rą ŕa řá ŗä yi yí ýi ÿï yı yį yn ri '
       'kı kí kî kï kį ķi ǩī sk il ik Ki KI '
       'Ex Éx Ęx Ẽx ex EX eX '
       'Ar Ár Aŕ Aŗ Ař Ǎř Ąŗ ar aR '
       'Am Ám Äm Ǎm Ąm Án Ån Añ Ań Aņ Aň Ǎň Ąņ an am '
       'Ap Áp Äp Ąp Ǎp Āp Ăp śt št şt șt sť sţ sț šť şţ șț '
       'Af Áf Åf Äf Ąf Ǎf af aF fA '
       'RO RÓ RÖ RÔ RŎ ŔO ŖO ŘO ŘŌ ŔŐ IR ON OR Ro rO ro RØ '
       'RS ŔS ŖS ŘS RŚ RŜ RŞ RŠ RȘ ŘŠ RA RÁ RÄ RÅ RĄ RǍ ŘÁ AR SR Rs Ra rs ra '
       'Ra Rá Rà Rä Rą Rǎ Ŕa Ŗa Řa Řå ra RA Ro Re '
       'es as és ęs ěs eś eš eș ęş ãs ás ąs ǎš aś aș ąş se sa ES AS Es As eS aS sh ea ad te ca st '
       'ST ŚT ŜȚ ȘŤ ŠŢ TS St Śt Ŝt Št Şt Șt Sť Sţ Sț Šť Șț st '
       'MY NY MÝ MŸ ŇY ÑŶ ŃỲ ŅỸ YM YN YT ÝT ŶŢ ŸŤ ỲȚ Yt yt My Ny my ny wi ow ww '
       'ÝÑ ŸŇ ŶŃ ýñ ÿň ŷń Yn yN Sw SW Śŵ ŠẂ RI ŔĮ ŘÏ Ri ri '
       'át ät ąt ǎt aţ ať aț ta tá tä tą tǎ ţa ťa ța '
       'ry rý rÿ rŷ rỳ rỹ ŕy ŗy řy ŕý řÿ Ry rY rf rw rv rn rm rs ra ri rl k. k, kw kv ky By yk Bý ký ýk xy sy Ly Sy KY XY YX Yv xý śy Lý Śy KÝ XŸ ÝX Ÿv ki kn Ka Ke Kn Ko Ku Kw '
       'ff fi fr fl ft ll lt tl tr xt xv vr ct tt lm di li ll lk lo ju in gh gi gr ip up op ca cu ys yi '
       'I’ y’ e’ I\' y\' e\' r. t. e. y, “W “K “L ,” X2 21 £5 46 03').split()
PAIRS+= [a+b for a,b in product('0123456789£X','0123456789')]
PAIRS=list(dict.fromkeys(PAIRS))
# Test line widths using neutral text and repeatable pair contexts.
LINES=('Tynecut Grotesk','Newcastle & Gateshead',
       'The river runs beneath the bridge.',
       'Light falls across the steel.',
       'NORTH BANK', 'SOUTH BANK', 'River Tyne',
       '0123456789 m²', '“North” and “South”',
       'Tęsknię za Łodzią. Đắk Lắk. Tiếng nói.','Į\u0307\u0301 i\u0307\u0303 j\u0307\u0300',
       'The bridge’s steel frame.','Il1 Illegal ID: lI1l AI',
       'A footpath follows the riverbank.','X21 £5 7.46 8.03 11:11 00:00')
LINES+=tuple(' '.join('H'+p+'n' for p in PAIRS[i:i+4])
             for i in range(0,len(PAIRS),4))
ALTS=('ss07','ss14','ss15','ss16','ss17','ss18','ss19')
ALT_TEXT='HIKXT•A ĤĮĶŢ ŤȚ À Tynecut'
DIGITS='0123456789'
NUMBERS=DIGITS+' '+''.join(a+b for a,b in product(DIGITS,repeat=2))+' £11.11 £88.00 07:45 22:38 X21'
# In a 2000-unit em a single unit is 0.007 pixels at 14px. Allow a few
# independent roundings in a combined kern, and more for stacked marks.
LIMITS={'advance':3,'kern':4,'Ty kern':2,'positioned advance':5,'offset':4,'mark origin':6,'line width':15,'Tynecut Grotesk width':10}


def require(ok,*context):
    if not ok:raise RuntimeError(*context)


def harfbuzz():
    binary=shutil.which('hb-shape')
    lib=ctypes.util.find_library('harfbuzz')
    if not lib and binary:
        file='libharfbuzz.dylib' if platform.system()=='Darwin' else 'libharfbuzz.so'
        lib=str(Path(binary).resolve().parents[1]/'lib'/file)
    require(lib,'HarfBuzz not found')
    hb=C.CDLL(lib)
    ptr,uint,integer=C.c_void_p,C.c_uint,C.c_int
    def bind(name,result,*args):
        fn=getattr(hb,'hb_'+name)
        fn.restype,fn.argtypes=result,args
    bind('version_string',C.c_char_p)
    bind('blob_create',ptr,ptr,uint,integer,ptr,ptr)
    bind('face_create',ptr,ptr,uint)
    bind('face_get_upem',uint,ptr)
    bind('font_create',ptr,ptr)
    bind('ot_font_set_funcs',None,ptr)
    bind('font_set_scale',None,ptr,integer,integer)
    bind('font_set_var_coords_design',None,ptr,ptr,uint)
    bind('buffer_create',ptr)
    bind('buffer_reset',None,ptr)
    bind('buffer_add_utf32',None,ptr,ptr,integer,uint,integer)
    bind('buffer_guess_segment_properties',None,ptr)
    bind('buffer_set_script',None,ptr,uint)
    bind('language_from_string',ptr,C.c_char_p,integer)
    bind('buffer_set_language',None,ptr,ptr)
    bind('shape',None,ptr,ptr,ptr,uint)
    bind('buffer_get_length',uint,ptr)
    for kind in ('infos','positions'):bind('buffer_get_glyph_'+kind,ptr,ptr,ptr)
    for obj in ('buffer','font','face','blob'):bind(obj+'_destroy',None,ptr)
    return hb


def tag(name):return int.from_bytes(name.encode('ascii'),'big')


class Face:
    def __init__(self,hb,path,upem):
        self.path=path
        self.hb=hb
        with TTFont(path,recalcTimestamp=False) as f:
            self.cmap=f.getBestCmap()
            self.glyphs=f.getGlyphOrder()
            self.axes=[a.axisTag for a in f['fvar'].axes]
            if f.flavor:
                f.flavor=None
                buf=BytesIO()
                f.save(buf)
                data=buf.getvalue()
            else:data=path.read_bytes()
        blob=hb.hb_blob_create(data,len(data),0,None,None)  # duplicate storage
        face=hb.hb_face_create(blob,0)
        require(hb.hb_face_get_upem(face)==upem,path,'wrong UPM')
        self.font=hb.hb_font_create(face)
        hb.hb_ot_font_set_funcs(self.font)
        hb.hb_font_set_scale(self.font,8000,8000)
        self.buf=hb.hb_buffer_create()
        self.lang=hb.hb_language_from_string(b'en',-1)
        hb.hb_face_destroy(face)
        hb.hb_blob_destroy(blob)

    def close(self):
        self.hb.hb_font_destroy(self.font)
        self.hb.hb_buffer_destroy(self.buf)

    def set(self,loc):
        values=dict(zip(('wght','TCUT','opsz'),loc))
        coords=(C.c_float*3)(*(values[a] for a in self.axes))
        self.hb.hb_font_set_var_coords_design(self.font,coords,3)

    def shape(self,text,features):
        hb,b=self.hb,self.buf
        hb.hb_buffer_reset(b)
        chars=np.fromiter(map(ord,text),dtype=np.uint32,count=len(text))
        hb.hb_buffer_add_utf32(b,chars.ctypes.data,len(chars),0,len(chars))
        hb.hb_buffer_set_language(b,self.lang)
        hb.hb_buffer_set_script(b,tag('Latn'))
        hb.hb_buffer_guess_segment_properties(b)
        records=[(tag(k.split('=')[0]),int(k.split('=')[1]) if '=' in k else 1,0,0xffffffff) for k in features]
        opts=np.array(records,dtype=np.uint32)
        hb.hb_shape(self.font,b,opts.ctypes.data,len(records))
        n=hb.hb_buffer_get_length(b)
        # Public hb_glyph_info_t and hb_glyph_position_t have five 32-bit fields.
        def read(address):
            return np.frombuffer(C.string_at(address,n*20),dtype=np.int32).reshape(n,5)
        info=read(hb.hb_buffer_get_glyph_infos(b,None))
        pos=read(hb.hb_buffer_get_glyph_positions(b,None))
        return info[:,(0,2)],pos[:,:4]


class Stats:
    def __init__(self):
        self.buckets={k:np.zeros(1,dtype=np.int64) for k in LIMITS}
        self.worst={}
        self.glyphs=self.runs=0

    def track(self,key,delta,detail):
        d=np.abs(delta).ravel()
        if not d.size:return
        maxval=int(d.max())
        if key not in self.worst or self.worst[key][0]<maxval:
            self.worst[key]=(maxval,detail(int(d.argmax())))
        freq=np.bincount(d)
        if len(self.buckets[key])<len(freq):self.buckets[key].resize(len(freq))
        self.buckets[key][:len(freq)]+=freq

    def summary(self):
        print(f'{self.glyphs:,} paired glyph results in {self.runs:,} paired runs')
        issues=[]
        for key,(value,detail) in self.worst.items():
            count=self.buckets[key]
            p99=np.searchsorted(np.cumsum(count),.99*count.sum())/4
            print(f'  {key}: max {value/4:g}u, p99 {p99:g}u, {count.sum():,} checks. {detail}')
            if value/4>LIMITS[key]:issues.append((key,value/4,LIMITS[key],detail))
        require(not issues,'Rounding budget exceeded',issues)


def unique_pairs(path,cmap):
    reverse={v:chr(k) for k,v in cmap.items() if not ud.combining(chr(k))}
    pairs=set()
    with TTFont(path) as font:
        for lookup in font['GPOS'].table.LookupList.Lookup:
            if lookup.LookupType not in (2,9):continue
            for sub in lookup.SubTable:
                # A large italic GPOS can wrap pair lookups in ExtensionPos.
                if lookup.LookupType==9:
                    if sub.ExtensionLookupType!=2:continue
                    sub=sub.ExtSubTable
                if sub.Format!=1:continue
                for first,group in zip(sub.Coverage.glyphs,sub.PairSet):
                    if first not in reverse:continue
                    for record in group.PairValueRecord:
                        if record.SecondGlyph in reverse:
                            pairs.add(reverse[first]+reverse[record.SecondGlyph])
    return sorted(pairs)


def resolve(folder,style,ext):
    root='TynecutGrotesk'+style
    p=folder/(root+'-VF.'+ext)
    return p if p.exists() else folder/(root+'[TCUT,opsz,wght].'+ext)


def check(hb,args,style,ext,stats):
    paths=[resolve(folder,style,ext) for folder in (args.reference,args.export)]
    a,b=faces=[Face(hb,p,upm) for p,upm in zip(paths,(8000,2000))]
    require(a.glyphs==b.glyphs and a.cmap==b.cmap,paths,'glyph order or cmap')
    chars=set(map(chr,a.cmap))
    doubles=[ch for ch in map(chr,range(0x2500)) if ud.name(ch,'').startswith('LATIN')
             and len(ud.normalize('NFD',ch))>2 and set(ud.normalize('NFD',ch))<=chars]
    require(len(doubles)>=72,'incomplete double-accent repertoire')
    accents=' '.join(doubles)+' '+' '.join(ud.normalize('NFD',ch) for ch in doubles)
    accents+=' x\u0304\u0301 X\u0304\u0301 j\u0302 i\u0301 e\u0328\u0304\u0301'
    text=' '.join(chr(x) for x in sorted(a.cmap) if not ud.combining(chr(x)))
    exhaustive=unique_pairs(paths[0],a.cmap) if args.all_pairs and ext=='ttf' else []
    print(paths[1].name,len(LOCATIONS),'locations,',len(PAIRS),'target pairs,',
          len(doubles),'double accents,',len(exhaustive),'extra encoded GPOS pairs at axis extremes',flush=True)

    def compare(text,features=(),bare=False):
        (ia,pa),(ib,pb)=[f.shape(text,features) for f in faces]
        desc=(paths[1].name,loc,features)
        require(np.array_equal(ia,ib) and np.all(ia[:,0]),desc,'glyphs or clusters changed')
        require(np.all(pa[:,1]==0) and np.all(pb[:,1]==0),desc,'unexpected vertical advance')
        def context(i):
            c=ia[i,1]
            return (desc,text[c],text[max(c-3,0):c+5])
        stats.glyphs+=len(ia)
        stats.runs+=1
        err=pb-pa
        stats.track('advance' if bare else 'positioned advance',err[:,0],context)
        placed=np.flatnonzero((pa[:,0]!=0)&(np.any(pa[:,2:]!=0,axis=1)|np.any(pb[:,2:]!=0,axis=1)))
        if len(placed):
            stats.track('offset',err[placed,2:],lambda i:context(placed[i//2]))
        # Relative to the current base origin, excluding preceding words.
        marks=np.flatnonzero((pa[:,0]==0)|(pb[:,0]==0))
        if len(marks):
            require(np.array_equal(pa[:,0]==0,pb[:,0]==0),desc,'zero-advance positions')
            last=np.maximum.accumulate(np.where(pa[:,0]!=0,np.arange(len(pa)),0))
            origin=err[marks,2:].copy()
            origin[:,0]+=err[last[marks],0]
            origin-=err[last[marks],2:]
            stats.track('mark origin',origin,lambda i:context(marks[i//2]))
        if text in LINES:
            stats.track('line width',np.array([err[:,0].sum()]),lambda i:(desc,text))
            if text==LINES[0]:
                stats.track('Tynecut Grotesk width',np.array([err[:,0].sum()]),lambda i:(desc,text))
        return ia[:,0],pa[:,0],pb[:,0]

    def kern(pairs,flags=()):
        sample=' '.join(pairs)
        g,adv0,adv1=compare(sample,flags)
        h,nom0,nom1=compare(sample,flags+('kern=0',),True)
        require(np.array_equal(g,h) and len(g)==len(sample),'pair clustering',loc,flags)
        delta=(adv1-nom1)-(adv0-nom0)
        stats.track('kern',delta[::3],lambda i:(paths[1].name,loc,flags,pairs[i]))
        if not flags and pairs==PAIRS:
            stats.track('Ty kern',delta[:1],lambda i:(paths[1].name,loc))
        return adv1[::3]-nom1[::3]

    try:
        for loc in LOCATIONS:
            for face in faces:face.set(loc)
            compare(text,('kern=0',),True)
            compare(accents)
            for line in LINES:compare(line)
            k=kern(PAIRS)
            if not style:require(k[0]<0,loc,'upright Ty lost its kern')
            kern(PAIRS,ALTS)
            if exhaustive and loc[0] in (300,400,700,900) and loc[1] in (0,28) and loc[2] in (7.5,16):
                kern(exhaustive)
            base=compare(ALT_TEXT)[0]
            for i,option in enumerate(ALTS):
                named=compare(ALT_TEXT,(option,))[0]
                require(np.flatnonzero(named[:7]!=base[:7]).tolist()==[i],loc,option,'alternate isolation')
            compare(ALT_TEXT,ALTS+('cpsp',))
            compare(ALT_TEXT,('aalt',))
            digits,_,widths=compare(DIGITS)
            require(len(set(widths))>1,loc,'missing proportional figures')
            require(np.array_equal(compare(DIGITS,('pnum',))[0],digits),loc,'pnum')
            ids,_,tab=compare(NUMBERS,('tnum',))
            require(len(set(ids[:10]))==10 and len({width for c,width in zip(NUMBERS,tab) if c in DIGITS})==1,loc,'tabular digits')
            supers=compare(DIGITS,('sups',))[0]
            require(np.array_equal(supers,compare('⁰¹²³⁴⁵⁶⁷⁸⁹')[0]),loc,'superscript digits')
    finally:
        for f in faces:f.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path)
    p.add_argument('export',type=Path)
    p.add_argument('--all-pairs',action='store_true',help='Include explicit GPOS text pairs at 16 corner positions')
    p.add_argument('--ttf-only',action='store_true')
    args=p.parse_args()
    hb=harfbuzz()
    print('HarfBuzz',hb.hb_version_string().decode(), '/ differences measured in 1/2000 em')
    stats=Stats()
    for style,ext in product(('','-Italic'),('ttf',) if args.ttf_only else ('ttf','woff2')):
        check(hb,args,style,ext,stats)
    stats.summary()
    print('PASS')


if __name__=='__main__':main()
