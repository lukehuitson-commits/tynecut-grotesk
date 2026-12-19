"""Run in the folder containing Fonts. HarfBuzz checks run when hb-shape is installed."""
from pathlib import Path
from itertools import product
import shutil, subprocess, json
import corecheck90, checks91
from checks91 import WEIGHTS, reference
from fontTools.ttLib import TTFont
from fontTools.varLib.models import supportScalar
from verify79 import figures, parity, require
from joins85 import JOINS
from quotes87 import SIZES, QUOTES

LABELS={'ss07':'Straight H','ss14':'Beam','ss15':'Keel',
        'ss16':'Truss','ss17':'Bridge','ss18':'Nut','ss19':'Straight A'}
INDIVIDUAL=('ss14','ss15','ss16','ss17','ss18')

def check(f,italic):
    figures(f,italic,'1.100')
    corecheck90.check(f)
    for table,tag in [('GSUB','ccmp'),('GPOS','mkmk'),('GPOS','mark')]:
        layout=f[table].table
        for record in layout.ScriptList.ScriptRecord:
            active=record.Script.DefaultLangSys.FeatureIndex
            require(tag in [layout.FeatureList.FeatureRecord[i].FeatureTag for i in active],tag)
        if tag=='mkmk':
            feature,=[r.Feature for r in layout.FeatureList.FeatureRecord if r.FeatureTag==tag]
            require([layout.LookupList.Lookup[i].LookupType for i in feature.LookupListIndex]==[6,6],'two mark chains')
    require(len(list(checks91.measure(f)))==len(WEIGHTS)*len(checks91.SIZES),'lower terminals and k')
    require(f['name'].getDebugName(1)=='Tynecut Grotesk','family')
    os2=f['OS/2']
    require(os2.version>=4 and os2.fsType==4,'OS/2 version or embedding flags',os2.version,os2.fsType)
    axes={a.axisTag:a for a in f['fvar'].axes}
    weight=axes['wght']
    require(os2.usWeightClass==400 and (weight.minValue,weight.defaultValue,weight.maxValue)==(300,400,900),'weight range and Regular')
    require(axes['opsz'].defaultValue==16 and all(i.coordinates['opsz']==16 for i in f['fvar'].instances),'optical defaults')
    names=f['name']
    menu=[(i.coordinates['wght'],names.getDebugName(i.subfamilyNameID)) for i in f['fvar'].instances]
    labels={300:'Light',400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',800:'ExtraBold',900:'Black'}
    expected=[(w,('Italic' if w==400 else label+' Italic') if italic else label) for w,label in labels.items()]
    require(menu==expected,'weight menu',menu)
    stat=f['STAT'].table
    idx=next(i for i,a in enumerate(stat.DesignAxisRecord.Axis) if a.AxisTag=='wght')
    require({a.Value:names.getDebugName(a.ValueNameID) for a in stat.AxisValueArray.AxisValue if a.AxisIndex==idx}==labels,'STAT weights')
    for w,design in ((300,-1),(350,-.5),(400,0),(450,1/22),(500,1/11),(600,4/11),(700,7/11),(800,9/11),(900,1)):
        mapped=f.normalizeLocation(dict(wght=w))['wght']
        require(abs(mapped-design)<.00008,'weight mapping',w,mapped)
    gsub=f['GSUB'].table
    features={r.FeatureTag:r.Feature for r in gsub.FeatureList.FeatureRecord}
    cmap=f.getBestCmap()
    def get(tag):
        return gsub.LookupList.Lookup[features[tag].LookupListIndex[0]].SubTable[0].mapping
    for tag,label in LABELS.items():
        require(f['name'].getDebugName(features[tag].FeatureParams.UINameID)==label,tag,'label')
    for rec in gsub.ScriptList.ScriptRecord:
        lang=rec.Script.DefaultLangSys
        if lang:
            require(set(LABELS)|{'pnum','tnum','aalt'}<={gsub.FeatureList.FeatureRecord[i].FeatureTag for i in lang.FeatureIndex},'optional features')
    union={}
    for tag,ch in zip(INDIVIDUAL,'IKXT•'):
        mapping=get(tag)
        require(cmap[ord(ch)] in mapping and not set(mapping)&set(union),tag,'selection')
        union.update(mapping)
    require('ss01' not in features,'unexpected grouped set')
    require('Crown' not in [n.toUnicode() for n in names.names],'obsolete label')
    require(all(n.endswith('.bridge') for n in get('ss17').values()),'Bridge T names')
    require(all(cmap[ord(c)] in get('ss17') for c in 'TŢŤȚ'),'accented T')
    axis=next(a for a in f['fvar'].axes if a.axisTag=='TCUT')
    require((axis.minValue,axis.defaultValue,axis.maxValue)==(0,28,28),'mitre range and default')
    require(all(i.coordinates['TCUT']==28 for i in f['fvar'].instances),'instance mitre')
    require(f.normalizeLocation({'TCUT':28})['TCUT']==0,'default outlines')
    require(set(union.values()).isdisjoint(cmap.values()),'alternate in default cmap')
    require(get('aalt')=={**union,**get('ss07'),**get('ss19')},'manual options')
    require(get('pnum')=={b:a for a,b in get('tnum').items()},'proportional figures')
    require(all(cmap[ord(c)] not in union for c in 'AHl1'),'changed default')
    require(len(f['glyf'][cmap[73]].coordinates)==4,'plain capital I')
    for c in 'WwNMVXKky':
        base=cmap[ord(c)]
        for name in {base,union.get(base,base)}:
            count=len(f['glyf'][name].coordinates)
            moves=JOINS[c,count]
            changes=f['gvar'].variations[name][-3:]
            for t in changes:
                require({i for i,v in enumerate(t.coordinates) if v!=(0,0)}==set(moves),name,'join locations')
            for w,o in product((300,350,400,450,500,525,600,700,800,900),(7.5,9,10.5,12,15)):
                loc=f.normalizeLocation(dict(wght=w,opsz=o,TCUT=28))
                expected=max(0,(10.5-o)/3)*max(0,min(1,1-loc["wght"]/(350/550)))
                for i in moves:
                    for j in (0,1):
                        delta=sum(t.coordinates[i][j]*supportScalar(loc,t.axes) for t in changes)
                        require(abs(delta-changes[0].coordinates[i][j]*expected)<.1,name,'optical ramp')
    # Quote fixtures predate both the Regular and Medium remaps.
    quotes={300:SIZES[300],400:SIZES[350],500:SIZES[400],700:SIZES[700],900:SIZES[900]}
    # Both halves of each double must match its corresponding single.
    # Landmark 2 is on the widest part of the head and 18 is the tail tip.
    for w,o,a in product(WEIGHTS,(7.5,10.5,15),(0,28)):
        gs=f.getGlyphSet(location=dict(wght=w,opsz=o,TCUT=a))
        radius,top,bottom,terminal=reference(w,quotes)
        for c in QUOTES:
            g=gs[cmap[ord(c)]]._getGlyphInstance()
            count=2 if c in '“”' else 1
            require(g.endPtsOfContours==[40*(j+1)-1 for j in range(count)],c,'topology')
            for i in range(0,40*count,40):
                p=g.coordinates[i:i+40]
                if o==15:
                    require(p[0]==p[1]==p[39] and p[36]==p[37]==p[38],c,'display cut')
                else:
                    opening=c in '‘“'
                    y=bottom+radius if opening else top-radius
                    tip=top if opening else bottom
                    require(abs(p[2][1]-y)<1 and abs(p[18][1]-tip)<1,c,'hook direction')
                    require(abs(abs(p[2][0]-p[35][0])-2*radius)<2,c,'head diameter')
                    require(abs(abs(p[19][1]-tip)-terminal)<1,c,'tail thickness')
    for w,o,a in product((300,350,400,450,500,525,600,700,800,900),(7.5,10.5,12,15),(0,28)):
        loc=dict(wght=w,opsz=o,TCUT=a)
        gs=f.getGlyphSet(location=loc)
        pts=gs[cmap[ord('l')]]._getGlyphInstance().coordinates
        foot=pts[6][0]-pts[5][0]
        require((foot>1)==(o<15 and w<700),'lowercase l foot',w,o,a)
        for c in 'cyrfçýřilgpıíļğ':
            n=cmap[ord(c)]
            gs[n]._getGlyphInstance()
            # HVAR and the gvar right phantom point represent the same advance.
            delta=sum(t.coordinates[-3][0]*supportScalar(gs.location,t.axes) for t in f['gvar'].variations[n])
            require(abs(gs[n].width-f['hmtx'][n][0]-delta)<1.1,n,'advance width')

def shape_checks(path):
    def shape(s,loc,features='kern'):
        args=['hb-shape',str(path),s,'--variations='+loc,'--features='+features,'--output-format=json','--no-glyph-names']
        return json.loads(subprocess.check_output(args))
    for w,o,a in product(WEIGHTS,(7.5,10.5,15),(0,28)):
        loc=f'wght={w},opsz={o},TCUT={a}'
        text='AHIKTX• ĮĶŢ ŤȚ Tyne Knew I’ve X21 £5 7.46 8.03 battery dry different coffees “We’re early,” ‘It’s Jo.’'
        text+=' '+corecheck90.ADDED+' Þór Guðrún Đakovo Ħamrun eéæœ'
        pairs=' '.join('A'+c for c in 'BDEFHIKLMNPR')
        for feature in ('kern','kern,ss07,ss14,ss15,ss19'):
            unkerned=shape(pairs,loc,feature.replace('kern','kern=0'))
            kerned=shape(pairs,loc,feature)
            require(all(kerned[i]['ax']<unkerned[i]['ax'] for i in range(0,len(kerned),3)),'A kern',feature,loc)
            probe='ARCHWAY An a1.'
            for c,b,k in zip(probe,shape(probe,loc,feature),shape(probe,loc,feature+',cpsp')):
                require((k['ax']-b['ax'],k['dx']-b['dx'])==((80,40) if c.isupper() else (0,0)),'cpsp',c,feature,loc)
        if w==400 and o==15 and 'Italic' not in path.name:
            delta=shape('Ty',loc)[0]['ax']-shape('Ty',loc,'kern=0')[0]['ax']
            require(delta==(-1400 if a==28 else -1360),'Ty regular',a,delta)
        basic=shape(text,loc)
        require(all(g['g']>0 for g in basic),'missing shaped glyph',loc)
        group=shape(text,loc,','.join(INDIVIDUAL))
        require(basic==shape(text,loc,'ss01'),'obsolete set')
        require(basic==shape(text,loc,'ss14=0,ss15=0,ss16=0,ss17=0,ss18=0'),'default options')
        for tag,letter in zip(INDIVIDUAL,'IKXT•'):
            probe='AHIKXT•'
            changed=[c for c,g,h in zip(probe,shape(probe,loc),shape(probe,loc,tag)) if g['g']!=h['g']]
            require(changed==[letter],tag,changed)
        if a==28:require(basic==shape(text,f'wght={w},opsz={o}'),'implicit cut')
        require(all(b['g']!=g['g'] for b,g in zip(basic[2:7],group[2:7])),'alternates')
        require(basic==shape(text,loc,'pnum,tnum=0'),'default figures')
        require(len({x['ax'] for x in shape('0123456789',loc,'tnum')})==1,'tabular')
        require(len({x['ax'] for x in shape('0123456789',loc,'kern=0')})>1,'widths')

if __name__=='__main__':
    paths=sorted(Path('Fonts').glob('TynecutGrotesk*.ttf'))
    require(len(paths)==2,'expected two fonts')
    for path in paths:
        with TTFont(path) as f, TTFont(path.with_suffix('.woff2')) as web:
            parity(f,web)
            for face in (f,web):check(face,'Italic' in path.name)
        if shutil.which('hb-shape'):shape_checks(path)
        print('Verified',path.name,'and WOFF2',flush=True)
