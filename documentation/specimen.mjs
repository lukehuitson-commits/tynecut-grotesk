/* Render the specimen using native HarfBuzz shaping and the finished font files.
   Run node documentation/specimen.mjs with hb-view and rsvg-convert installed. */
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {join, dirname} from 'node:path'
import {writeFileSync} from 'node:fs'
const out=dirname(fileURLToPath(import.meta.url))
const faces=join(out,'..','fonts','ttf')
const green='#063b33', cream='#f6f4e9', yellow='#ffcf00'
let sheet=[], n=0
const box=(x,y,w,h,colour)=>sheet.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${colour}"/>`)
function type(text,x,y,size,weight=400,cut=28,ink=cream,italic=false,align='left',fit=0) {
 const file=join(faces,'TynecutGrotesk'+(italic?'-Italic':'')+'[SHRP,opsz,wght].ttf')
 const svg=execFileSync('hb-view',[file,text,'--font-size=500','--margin=0','--output-format=svg','--variations=opsz=16,wght='+weight+',SHRP='+(cut*100/28)],{encoding:'utf8'})
 const width=Number(svg.match(/width="([\d.]+)"/)[1])
 const baseline=Number(svg.match(/<use .*? y="([\d.]+)"/)[1])
 const scale=fit ? fit/width : size/500
 const left=align==='right'? x-width*scale:x
 const shapes=svg.match(/<defs>[\s\S]+?<\/defs>/)[0]+svg.match(/<use [^>]+\/>/g).join('')
 sheet.push(`<g aria-label="${text.replaceAll('&','&amp;')}" transform="translate(${left} ${y}) scale(${scale}) translate(0 ${-baseline})" fill="${ink}">${shapes.replaceAll('glyph-','run'+n+++'-')}</g>`)
}
function save(name,title) {
 const svg=`<svg viewBox="0 0 760 506" width="760" height="506" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" role="img"><title>${title}</title>\n${sheet.join('\n')}\n</svg>`
 execFileSync('rsvg-convert',['-o',join(out,name+'.png')],{input:svg})
 sheet=[]; n=0
}
box(0,0,760,506,green)
type('Newcastle & Gateshead',36,43,19,450)
type('28°',724,43,20,600,28,yellow,false,'right')
box(37,63,686,1,'#4b7369')
type('Tynecut',35,215,0,620,28,cream,false,'left',680)
type('Grotesk',28,406,0,480,28,yellow,true,'left',678)
box(37,439,686,1,'#4b7369')
type('Light',36,477,20,300)
type('Regular',116,477,20,400)
type('Medium',212,477,20,500)
type('SemiBold',315,477,20,600)
type('Bold',437,477,20,700)
type('ExtraBold',519,477,20,800)
type('Black',724,477,20,900,28,cream,false,'right')
save('specimen','Tynecut Grotesk in upright and italic, with seven named weights')
box(0,0,760,506,cream)
type('Sharpness',34,47,23,550,28,green)
type('Medium',724,47,21,500,28,green,false,'right')
for (const [i,angle] of [0,14,28].entries()) {
 const y=73+i*141
 box(36,y,688,1,'#b2c2b6')
 type('High Level',30,y+98,111,500,angle,green)
 if(i===2)box(611,y+30,112,71,yellow)
 type(angle+'°',703,y+80,39,500,angle,green,false,'right')
}
save('mitre','High Level at zero, fourteen and twenty-eight degrees')
