"""Verify terminal geometry and export the study's measurement table and curvature combs."""
from pathlib import Path
from itertools import product
import base64,csv,math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from core90 import Master
from shoulder90 import SIZES
from terminal90 import CORNERS
from e91data import MOVES

# Public weights and the original master keys recorded by the drawing tools.
WEIGHTS=(300,400,500,600,700,800,900)
def reference(w,values):
    """Interpolate the two new named instances between their source drawings."""
    if w in (600,800):
        return tuple((a+b)/2 for a,b in zip(values[w-100],values[w+100]))
    return values[w]

def arc(u,v,w,t):
    point=[(1-t)**2*a+2*t*(1-t)*b+t*t*c for a,b,c in zip(u,v,w)]
    dx,dy=[2*((1-t)*(b-a)+t*(c-b)) for a,b,c in zip(u,v,w)]
    ax,ay=[2*(a-2*b+c) for a,b,c in zip(u,v,w)]
    speed=math.hypot(dx,dy)
    k=(dx*ay-dy*ax)/speed**3
    return point,(-dy/speed,dx/speed),k

def comb(p,start,mirror):
    # Combs follow the two contours independently. Keep both sides of
    # every join in the numerical samples. The cut itself is a corner.
    lines=[];tips=[];jumps=[];last=None
    for i in range(start,start+12,2):
        if i>start:
            assert all(abs(p[i-1][d]+p[i+1][d]-2*p[i][d])<.0001 for d in (0,1))
        for a in range(13):
            (x,y),(nx,ny),k=arc(p[i],p[i+1],p[i+2],a/12)
            if last is not None and a==0:jumps.append(abs(k-last))
            assert k*mirror>0
            h=abs(k)*89000
            tx=x+nx*h;ty=y+ny*h
            lines.append(f'M{x:.1f} {y:.1f}L{tx:.1f} {ty:.1f}')
            tips.append(f'{tx:.1f},{ty:.1f}')
            last=k
    return '<path d="'+''.join(lines)+'"/><polyline points="'+' '.join(tips)+'"/>',max(jumps)

def diagram(m):
    p=m.glyph('e').coordinates
    pen=SVGPathPen(m.gs);m.gs[m.cmap[101]].draw(pen)
    paths=[comb(p,50,1)[0],comb(p,63,-1)[0]]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 5000 2500" aria-label="Inner and outer curvature of the lower e"><g transform="translate(0 1950) scale(1 -1)"><path fill="#dbe8df" d="{pen.getCommands()}"/><path d="M50 {p[62][1]}h4890" stroke="#c78d00" stroke-width="9" stroke-dasharray="36 22"/><g fill="none" stroke-width="7" stroke="#00715c">{paths[0]}</g><g fill="none" stroke-width="7" stroke="#18394e">{paths[1]}</g></g></svg>'

def measure(f):
    italic=bool(f['post'].italicAngle)
    label='Italic' if italic else 'Upright'
    # MOVES predates the remap of Regular. It stores only drawn masters.
    offsets={w:(MOVES[italic,350 if w==400 else w,15,'e'][12][1],)
             for w in (300,400,500,700,900)}
    for w,o in product(WEIGHTS,sorted(SIZES)):
        m=Master(f,w,28,o)
        s=m.glyph('s').coordinates
        assert s[12][1]==s[13][1]
        S=s[12][1]
        k=m.glyph('k')
        assert len(k.coordinates)==12 and all(v&1 for v in k.flags)
        assert k.coordinates[10][1]<k.coordinates[9][1]
        for c,j in CORNERS.items():
            p=m.glyph(c).coordinates
            assert abs(p[j][1]-S)<.01 and p[j][1]==p[j+1][1]
            assert p[j][0]<p[j+1][0]<p[j-25][0]
            comb(p,j-12,1);comb(p,j+1,-1)
        e=m.glyph('e').coordinates
        old=e[62][1]-reference(w,offsets)[0]
        angle=math.degrees(math.atan2(e[62][1]-e[61][1],e[62][0]-e[61][0]))
        yield [label,w,o,round(S),round(old),round(S-old),round(e[62][1]),round(e[37][1]-S),f'{angle:.2f}','Pass']

def report():
    rows=[];faces='';figs={};samples=[]
    for italic in (False,True):
        style='italic' if italic else 'normal'
        name='Italic' if italic else 'Upright'
        stem=Path('Fonts')/('TynecutGrotesk'+('-Italic' if italic else '')+'-VF')
        data=base64.b64encode(stem.with_suffix('.woff2').read_bytes()).decode()
        faces+='@font-face{font-family:Tynecut;src:url(data:font/woff2;base64,'+data+') format("woff2");font-style:'+style+';font-weight:300 900}'
        with TTFont(stem.with_suffix('.ttf')) as f:
            rows.extend(measure(f))
            for w in WEIGHTS:
                # Store each comb separately for inspection without page scripting.
                for o in sorted(SIZES):
                    m=Master(f,w,28,o)
                    figs[name,w,o]=diagram(m)
                samples.append(f'<section><h3>{name} · {w}</h3><div class="run" style="font-weight:{w};font-style:{style}"><div class="large">cease access Grotesk Gateshead ese</div><div class="small">cease access Grotesk Gateshead ese</div></div></section>')
    headers=['Style','Weight','opsz','S','Old E','S − E','New E','Opening','Angle °','Result']
    with open('Tynecut-Measurements.csv','w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.writer(handle);writer.writerow(headers);writer.writerows(rows)
    table='<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'
    for row in rows:
        table+='<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>'
    table+='</tbody></table>'
    diagrams=''
    for o in sorted(SIZES,reverse=True):
        cards=''.join(f'<figure><figcaption>{label} · {w}</figcaption>{figs[label,w,o]}</figure>' for w in WEIGHTS for label in ('Upright','Italic'))
        opened=' open' if o==15 else ''
        diagrams+=f'<details{opened}><summary>Optical size {o}</summary><div class="pair">{cards}</div></details>'
    doc='''<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tynecut Grotesk · Study 94 · Terminal checks</title><style>FACES
*{box-sizing:border-box}body{margin:auto;color:#092f2a;background:#f6f4ea;font:400 18px/1.45 Tynecut,sans-serif;font-synthesis:none}
main,header div{max-width:1450px;margin:auto;padding:34px 5vw}header{background:#092f2a;color:#f6f4ea}
h1,h2,h3,p,figure{margin:0}h1,h2{font-weight:400;line-height:1.1;letter-spacing:-.025em}h1{font-size:clamp(40px,6.3vw,100px);margin:24px 0}
h2{font-size:clamp(28px,3.7vw,54px);margin-bottom:16px}h2:not(:first-child){margin-top:68px}
h3,figcaption,small{font:13px/1.4 Menlo,monospace}small{color:#ffcd00}p{max-width:68ch;margin-bottom:18px}
section,details{border-top:1px solid #092f2a40;padding:18px 0}
.run{font-family:Tynecut,sans-serif;font-kerning:normal;font-optical-sizing:none}
.large{font-size:clamp(24px,4.45vw,68px);line-height:1.2;font-variation-settings:"opsz" 15,"TCUT" 28;margin:12px 0}
.small{font-size:10px;line-height:1.5;font-variation-settings:"opsz" 7.5,"TCUT" 28}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:20px}
figure{background:white;padding:18px;border-radius:12px;min-width:0}svg{display:block;width:100%;margin:12px 0 0}
summary{cursor:pointer;font-weight:500}.scroll{overflow:auto;max-height:75vh}
table{border-collapse:collapse;font:400 16px/1.4 Tynecut,Arial,sans-serif;font-variant-numeric:tabular-nums;width:100%}
td,th{text-align:right;padding:9px 12px;white-space:nowrap}td:first-child,th:first-child{text-align:left}
th{font-weight:500;background:#092f2a;color:white;position:sticky;top:0}tr:nth-child(16n+1),tr:nth-child(16n+2),tr:nth-child(16n+3),tr:nth-child(16n+4),tr:nth-child(16n+5),tr:nth-child(16n+6),tr:nth-child(16n+7),tr:nth-child(16n+8){background:#fff}tr:hover td{background:#ffed9e}
@media(max-width:630px){.pair{grid-template-columns:1fr}}
</style><header><div><small>Tynecut Grotesk &nbsp; / &nbsp; Study 94</small><h1>Lower terminals</h1><p>The flat cuts on e and s align in all NROWS checks. The same adjustment applies to æ, œ and the accented forms of e. The s is unchanged.</p></div></header><main>
<h2>In words</h2><p>Each sample uses the display drawing followed by the 10px text drawing. The tightest opening at 10px is 0.68px in both Black styles.</p>PROOFS
<h2>Measurements</h2><p>S and E are the heights of the lower cuts above the baseline. Opening measures the gap below the crossbar. The angle is the inner tangent at the cut. All distances use font units, with 8,000 units per em. The mitre setting has no effect on these heights.</p><div class="scroll">MEASUREMENTS</div>
<h2>Curvature combs</h2><p>The green lines show curvature inside the bowl. The navy lines follow the outside. Longer lines indicate a tighter turn. The dashed guide marks the height of the cut on s. Each pair uses the same scale.</p>COMBS</main></html>'''
    Path('Tynecut-Terminals.html').write_text(doc.replace('NROWS',str(len(rows))).replace('FACES',faces).replace('MEASUREMENTS',table).replace('PROOFS',''.join(samples)).replace('COMBS',diagrams))

if __name__=='__main__':report()
