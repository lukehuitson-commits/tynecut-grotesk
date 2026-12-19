"""Tynecut Grotesk. Original drawings in y-up font units. Run with Python 3, fonttools and brotli."""
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.fontBuilder import FontBuilder
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.varLib import build
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
import math
import loops, crown, families, shoulder, optical, marks, markpen
import counters70, outer71, markcurves70, insideS72
import small, bowls, caps, figures, caps12, shoulders12
# Keep proof 10's design coordinates separate from CSS weight classes.
styles = {300:('Light',200),400:('Regular',400),700:('Bold',600),900:('Black',800)}
def drawing(c,w,angle=28):
 if c in ("n","h","m","u"):return shoulder,shoulder.design(c,w)
 if c in families.modules:
  module=families.modules[c]
  return module,module.design(c,w)
 if c in bowls.group:return small,bowls.bowl(c,w,angle)
 module=small if c.islower() else caps if c.isupper() else figures
 return module, module.paths(c,w) if hasattr(module,'paths') else None

from spacing import bearings,positioning,round_sides
D={}
def draw(c,w,*parts):D[c]=(w,parts)
# Open paths have a split at their first point. A Z keeps the counter closed.
def oval(x,y,w,h,closed=False):
 a=w/2;b=h/2;u=x+a;v=y+b;r=x+w;t=y+h;i=a*.552285;j=b*.552285
 return f'M{u} {y} C{u+i} {y} {r} {v-j} {r} {v} S{u+i} {t} {u} {t} S{x} {v+j} {x} {v} S{u-i} {y} {u} {y}'+('Z' if closed else '')
def box(w,h=700,y=0,x=0):
 return f'M{x+w/2} {y} H{x+w} V{y+h} H{x} V{y} H{x+w/2}'
def ring(c,w,h,y=0,d=146):
 draw(c,w,oval(0,y,w,h),oval(d,y+127,w-2*d,h-254,True))
draw('A',650,'M76 0 H152 L197 143 H451 L498 0 H650 L405 700 H247 L0 0 H76','M234 260 L324 548 L414 260Z')
draw('B',563,'M228 0 H330 C483 0 563 77 563 202 Q563 325 451 362 Q538 402 538 514 C538 635 453 700 311 700 H0 V0 H228','M145 410 V581 H294 Q392 581 392 498 Q392 410 297 410Z','M145 119 V297 H310 Q414 297 414 210 Q414 119 310 119Z')
draw('C',630,'M334 -12 C515 -12 616 98 630 237 H482 C467 163 417 116 334 116 C216 116 151 206 151 350 S216 584 334 584 Q456 584 480 469 H629 C610 621 503 712 334 712 C124 712 0 563 0 350 S124 -12 334 -12')
draw('D',610,'M214 0 H266 C490 0 610 126 610 350 S490 700 266 700 H0 V0 H214','M148 128 V572 H256 C397 572 458 498 458 350 S397 128 256 128Z')
draw('E',504,'M246 0 H504 V125 H147 V297 H459 V419 H147 V575 H500 V700 H0 V0 H246')
draw('F',488,'M74 0 H148 V274 H448 V398 H148 V574 H488 V700 H0 V0 H74')
# G returns to its bar in one curve. The rise of the first right handle
# is 156 * (195/205)^2, matching the curvature at the base of the left arc.
draw('G',680,'M351 -12 C546 -12 680 129.15 680 350 V405 H364 V275 H544 C525 176 455 118 351 118 C221 118 130 219 130 350 S221 582 351 582 Q488 582 539 472 H673 C637 616 517 712 351 712 C146 712 0 556 0 350 S146 -12 351 -12')
draw('H',577,'M74 0 H148 V290 H429 V0 H577 V700 H429 V420 H148 V700 H0 V0 H74')
draw('I',148,box(148))
draw('J',469,'M230 -12 Q469 -12 469 236 V700 H321 V232 Q321 116 233 116 Q145 116 145 221 V258 H0 V212 Q0 -12 230 -12')
draw('K',606,'M74 0 H148 V211 L226 298 L426 0 H606 L327 405 L590 700 H407 L148 391 V700 H0 V0 H74')
draw('L',478,'M225 0 H478 V128 H148 V700 H0 V0 H225')
draw('M',732,'M69 0 H138 V473 L299 0 H433 L594 473 V0 H732 V700 H531 L366 204 L201 700 H0 V0 H69')
draw('N',582,'M71 0 H142 V460 L428 0 H582 V700 H440 V240 L154 700 H0 V0 H71')
ring('O',680,724,-12,151)
draw('P',548,'M74 0 H148 V239 H300 C466 239 548 325 548 471 S460 700 301 700 H0 V0 H74','M148 363 V576 H282 Q398 576 398 471 Q398 363 282 363Z')
draw('Q',686,'M340 -12 Q437 -12 505 24 L579 -54 L674 32 L602 105 Q680 198 680 350 C680 566 551 712 340 712 S0 566 0 350 S129 -12 340 -12','M340 115 C216 115 151 207 151 350 S216 585 340 585 S529 493 529 350 Q529 268 501 216 L430 291 L339 207 L415 127 Q382 115 340 115Z')
draw('R',575,'M74 0 H148 V254 H270 L411 0 H575 L410 280 Q543 325 543 482 Q543 700 290 700 H0 V0 H74','M148 375 V576 H281 Q394 576 394 476 Q394 375 281 375Z')
def ess(c,w,h):
 p='M280 -12 C448 -12 562 70 562 209 C562 341 475 390 326 423 L243 442 Q158 462 158 511 Q158 591 277 591 Q395 591 403 493 L546 493 Q531 712 280 712 C114 712 13 627 13 503 C13 380 88 327 225 296 L317 275 Q414 253 414 196 Q414 109 283 109 Q149 109 144 225 L0 225 Q6 -12 280 -12'
 import re
 i=iter([w/562,h/724]*100)
 draw(c,w,re.sub('[0-9]+',lambda m:str(round(int(m[0])*next(i))),p))
ess('S',562,724)
draw('T',568,'M284 0 H358 V573 H568 V700 H0 V573 H210 V0 H284')
draw('U',582,'M291 -12 Q582 -12 582 278 V700 H434 V274 Q434 117 291 117 Q148 117 148 274 V700 H0 V278 Q0 -12 291 -12')
draw('V',633,'M316 0 H399 L633 700 H478 L317 173 L156 700 H0 L233 0 H316')
draw('W',914,'M260 0 H335 L457 471 L579 0 H732 L914 700 H762 L652 197 L529 700 H385 L262 197 L152 700 H0 L182 0 H260')
draw('X',622,'M84 0 H168 L310 244 L453 0 H622 L399 359 L609 700 H444 L312 471 L180 700 H13 L223 359 L0 0 H84')
draw('Y',622,'M311 0 H385 V265 L622 700 H460 L311 405 L162 700 H0 L237 265 V0 H311')
draw('Z',538,'M268 0 H538 V125 H181 L532 587 V700 H13 V575 H351 L0 112 V0 H268')
draw('a',477,'M173 -11 Q280 -11 337 62 L346 0 H477 Q466 39 466 122 V333 Q466 530 246 530 Q37 530 19 356 H151 Q159 426 239 426 Q329 426 329 349 V327 L189 308 Q0 286 0 139 Q0 -11 173 -11','M204 91 Q137 91 137 149 Q137 205 222 217 L329 233 V196 Q329 91 204 91Z')
bowl='M284 -11 C423 -11 504 99 504 259 S423 530 284 530 Q192 530 140 459 V724 H0 V0 H133 V65 Q185 -11 284 -11'
eye=oval(136,103,226,313,True)
draw('b',504,bowl,eye)
def flip(c,new,X,Y):
 pen=RecordingPen()
 w,parts=D[c];out=[]
 for p in parts:
  pen=RecordingPen();parse_path(p,pen);s=''
  for t,pts in pen.value:
   s+=dict(moveTo='M',lineTo='L',curveTo='C',qCurveTo='Q',closePath='Z',endPath='')[t]+''.join(f'{w-x if X else x} {519-y if Y else y} ' for x,y in pts)
  if Y:s=s.replace('724.0','724.0')
  out.append(s)
 draw(new,w,*out)
flip('b','d',1,0)
draw('p',504,'M70 -195 H140 V59 Q192 -11 284 -11 C423 -11 504 99 504 259 S423 530 284 530 Q186 530 133 454 V519 H0 V-195 H70',eye)
flip('p','q',1,0)
draw('c',486,'M253 -11 Q455 -11 486 186 H349 Q333 102 254 102 Q142 102 142 259 Q142 417 254 417 Q333 417 348 336 H485 Q458 530 253 530 C96 530 0 419 0 259 S96 -11 253 -11')
draw('e',496,'M256 -11 Q439 -11 490 148 H353 Q328 94 258 94 Q151 94 139 216 H496 V251 Q496 530 250 530 C94 530 0 417 0 259 Q0 -11 256 -11','M140 308 Q155 426 250 426 Q346 426 356 308Z')
draw('f',319,'M149 0 H219 V411 H319 V519 H219 V548 Q219 615 286 615 H319 V724 H254 Q79 724 79 554 V519 H0 V411 H79 V0 H149')
draw('g',506,'M245 -205 Q506 -205 506 41 V519 H372 V455 Q320 530 219 530 C83 530 0 425 0 268 S83 8 219 8 Q318 8 366 75 V31 Q366 -97 251 -97 Q162 -97 149 -39 H9 Q28 -205 245 -205',oval(142,119,228,300,True))
for c,top in [('h',724),('n',519)]:
 draw(c,470,f'M70 0 H140 V288 Q140 413 245 413 Q330 413 330 309 V0 H470 V338 Q470 530 295 530 Q194 530 140 451 V{top} H0 V0 H70')
draw('i',140,box(140,519),box(140,126,598)+'Z')
draw('j',218,'M72 -195 Q218 -195 218 -37 V519 H78 V-24 Q78 -83 23 -83 H0 V-195 H72',box(140,126,598,78)+'Z')
draw('k',483,'M70 0 H140 V160 L195 216 L325 0 H483 L292 316 L475 519 H308 L140 318 V724 H0 V0 H70')
draw('l',140,box(140,724))
draw('m',735,'M70 0 H140 V299 Q140 413 234 413 Q298 413 298 321 V0 H437 V299 Q437 413 531 413 Q595 413 595 321 V0 H735 V351 Q735 530 570 530 Q469 530 414 446 Q379 530 270 530 Q185 530 134 453 V519 H0 V0 H70')
ring('o',510,541,-11,142)
draw('r',308,'M70 0 H140 V237 Q140 385 278 385 H308 V528 Q182 533 134 423 V519 H0 V0 H70')
ess('s',444,540)
draw('t',321,'M226 -6 H321 V106 H275 Q218 106 218 166 V411 H321 V519 H218 V668 H78 V519 H0 V411 H78 V151 Q78 -6 226 -6')
draw('u',470,'M175 -11 Q276 -11 335 68 V0 H470 V519 H330 V231 Q330 106 225 106 Q140 106 140 210 V519 H0 V181 Q0 -11 175 -11')
draw('v',494,'M247 0 H326 L494 519 H349 L247 154 L145 519 H0 L168 0 H247')
draw('w',716,'M205 0 H276 L358 335 L440 0 H582 L716 519 H578 L504 162 L418 519 H298 L212 162 L138 519 H0 L134 0 H205')
draw('x',478,'M78 0 H156 L239 152 L322 0 H478 L319 265 L471 519 H318 L239 376 L160 519 H7 L159 265 L0 0 H78')
draw('y',496,'M120 -195 Q254 -195 309 -42 L496 519 H351 L249 166 L145 519 H0 L180 14 Q164 -79 90 -79 H44 V-195 H120')
draw('z',435,'M218 0 H435 V111 H176 L430 418 V519 H9 V408 H254 L0 101 V0 H218')
ring('0',558,724,-12,144)
draw('1',305,'M232 0 H305 V700 H185 Q145 609 0 598 V487 H159 V0 H232')
draw('2',520,'M260 0 H520 V124 H186 Q202 156 326 242 Q515 365 515 504 Q515 712 270 712 Q13 712 12 466 H155 Q157 590 265 590 Q368 590 368 499 Q368 428 224 326 Q0 180 0 38 V0 H260')
draw('3',533,'M263 -12 Q533 -12 533 201 Q533 325 416 363 Q515 405 515 518 Q515 712 264 712 Q30 712 16 493 H157 Q165 593 267 593 Q367 593 367 505 Q367 418 255 418 H194 V303 H260 Q384 303 384 206 Q384 107 265 107 Q149 107 144 219 H0 Q6 -12 263 -12')
draw('4',573,'M402 0 H473 V139 H573 V257 H473 V700 H303 L0 247 V139 H331 V0 H402','M143 257 L331 548 V257Z')
draw('5',532,'M260 -12 Q532 -12 532 235 Q532 464 316 464 Q230 464 182 424 L201 579 H489 V700 H86 L38 312 L165 300 Q198 351 267 351 Q384 351 384 232 Q384 107 262 107 Q160 107 145 196 H0 Q15 -12 260 -12')
draw('6',546,'M282 -12 Q546 -12 546 231 Q546 460 325 460 Q213 460 147 381 Q150 593 289 593 Q364 593 384 525 H530 Q503 712 290 712 Q0 712 0 329 Q0 -12 282 -12',oval(157,105,242,242,True))
draw('7',507,'M194 0 H272 Q285 307 507 591 V700 H0 V575 H348 Q139 299 116 0 H194')
draw('8',554,'M277 -12 Q554 -12 554 195 Q554 318 434 365 Q532 411 532 519 Q532 712 277 712 Q22 712 22 519 Q22 411 120 365 Q0 318 0 195 Q0 -12 277 -12',oval(149,104,256,204,True),oval(166,421,222,176,True))
flip('6','9',1,1)
draw('9',546,'M256 -12 Q546 -12 546 371 Q546 712 264 712 Q0 712 0 469 Q0 240 221 240 Q333 240 399 319 Q396 107 257 107 Q182 107 162 175 H16 Q43 -12 256 -12',oval(147,353,242,242,True))
draw('.',142,box(142,140))
draw(',',142,'M60 -145 Q142 -119 142 14 V140 H0 V0 H60 Q60 -51 0 -65 V-153 L60 -145')
for c,w,y in [('-',298,218),('–',495,218),('—',850,218),('_',520,-155),('=',443,147)]:
 draw(c,w,box(w,101,y),*([box(w,101,345)+'Z'] if c=='=' else []))
draw(':',142,box(142,140),box(142,140,379)+'Z')
draw(';',142,*D[','][1],box(142,140,379)+'Z')
draw('!',150,box(140,135,0,5),'M22 229 H128 L150 700 H0Z')
draw('?',468,box(135,132,0,162),'M166 228 H292 Q292 283 368 340 Q468 409 468 511 Q468 712 237 712 Q0 712 0 482 H137 Q137 596 234 596 Q325 596 325 512 Q325 467 248 403 Q166 343 166 228Z')
draw('+',476,'M238 58 H296 V238 H476 V354 H296 V534 H180 V354 H0 V238 H180 V58 H238')
draw('/',361,'M60 -96 H120 L361 724 H241 L0 -96 H60')
draw('(',277,'M204 -153 H277 Q140 61 140 285 Q140 509 277 723 H141 Q0 524 0 285 Q0 46 141 -153 H204')
flip('(',')',1,0)
draw("'",106,box(106,189,511))
draw('"',282,box(106,189,511),box(106,189,511,176))
draw('%',734,oval(0,397,268,315),oval(92,484,84,141,True),oval(466,-12,268,315),oval(558,75,84,141,True),'M175 0 H228 L612 700 H506 L122 0 H175')
draw('&',0)  # loops.plot supplies the outline and advance.
draw('£',506,'M244 0 H506 V119 H204 Q246 168 230 266 H395 V370 H210 Q163 594 290 594 Q367 594 372 503 H505 Q499 712 286 712 Q21 712 71 370 H0 V266 H90 Q115 151 7 92 V0 H244')
draw('#',556,'M122 0 H171 L207 171 H315 L279 0 H378 L414 171 H530 V273 H435 L467 427 H556 V529 H488 L524 700 H425 L389 529 H281 L317 700 H218 L182 529 H65 V427 H161 L129 273 H0 V171 H108 L72 0 H122','M228 273 L260 427 H368 L336 273Z')
draw('*',368,'M78 349 L119 320 L184 418 L249 320 L331 378 L260 471 L368 506 L338 599 L232 561 V678 H136 V561 L30 599 L0 506 L108 471 L37 378 L78 349')
# Second drawing pass. Wide circular bowls, softened shoulders and round dots.
draw('O',724,oval(0,-12,724,724),oval(128,116,468,468,True))
ring('o',542,542,-11,128)
draw('b',542,'M293 -11 C436 -11 542 106 542 260 S436 531 293 531 C221 531 163 500 130 452 V730 H0 V0 H130 V68 C163 20 221 -11 293 -11',oval(123,110,288,300,True))
flip('b','d',1,0)
draw('p',542,'M65 -205 H130 V68 C163 20 221 -11 293 -11 C436 -11 542 106 542 260 S436 531 293 531 C221 531 163 500 130 452 V520 H0 V-205 H65',oval(123,110,288,300,True))
flip('p','q',1,0)
draw('a',542,'M249 -11 C321 -11 379 20 412 68 V0 H542 V520 H412 V452 C379 500 321 531 249 531 C106 531 0 414 0 260 S106 -11 249 -11',oval(131,110,288,300,True))
draw('g',542,'M267 -218 C432 -218 542 -125 542 42 V520 H412 V452 C377 503 317 531 249 531 C106 531 0 416 0 266 S106 2 249 2 C320 2 376 30 412 79 V39 C412 -56 356 -105 267 -105 C192 -105 146 -84 123 -42 H0 C20 -139 119 -218 267 -218',oval(131,116,288,298,True))
draw('c',513,'M270 -11 C398 -11 489 65 513 175 H381 C360 133 322 108 270 108 C185 108 131 174 131 260 S185 412 270 412 C322 412 360 387 381 345 H513 C489 455 398 531 270 531 C116 531 0 414 0 260 S116 -11 270 -11')
draw('C',687,'M358 -12 C526 -12 647 86 682 225 H546 C517 161 447 119 358 119 C229 119 140 219 140 350 S229 581 358 581 C447 581 517 539 546 475 H682 C647 614 526 712 358 712 C155 712 0 556 0 350 S155 -12 358 -12')
draw('e',521,'M270 -11 C392 -11 479 53 511 146 H376 C355 114 318 95 269 95 C194 95 140 143 130 214 H518 Q521 234 521 258 C521 418 420 531 264 531 C111 531 0 414 0 260 C0 101 112 -11 270 -11','M131 308 C143 377 195 424 263 424 C336 424 382 378 392 308Z')
for c,top in [('h',730),('n',520)]:
 draw(c,488,f'M65 0 H130 V285 C130 362 179 413 249 413 C319 413 358 369 358 291 V0 H488 V310 C488 446 414 531 290 531 Q182 531 130 451 V{top} H0 V0 H65')
draw('u',488,'M198 -11 Q306 -11 358 69 V0 H488 V520 H358 V235 C358 158 309 107 239 107 C169 107 130 151 130 229 V520 H0 V210 C0 74 74 -11 198 -11')
draw('i',154,box(130,520,0,12),oval(0,595,154,154,True))
draw('j',235,'M65 -205 Q223 -205 223 -36 V520 H93 V-21 Q93 -91 29 -91 H0 V-205 H65',oval(81,595,154,154,True))
draw('l',130,box(130,730))
draw('r',310,'M65 0 H130 V242 C130 351 191 399 274 399 H310 V529 Q176 533 130 431 V520 H0 V0 H65')
draw('m',806,'M65 0 H130 V291 C130 367 175 413 237 413 C303 413 338 371 338 299 V0 H468 V291 C468 367 513 413 575 413 C641 413 676 371 676 299 V0 H806 V321 C806 457 728 531 613 531 Q494 531 437 439 Q388 531 274 531 Q180 531 130 454 V520 H0 V0 H65')
draw('.',150,oval(0,-7,150,150,True))
draw(':',150,oval(0,-7,150,150,True),oval(0,377,150,150,True))
for c in '!?':draw(c,D[c][0],oval(D[c][0]/2-75,-7,150,150,True),D[c][1][1])
# Proof 04. Design coordinates in thousandths of an em, stored at 8x.
draw('H',577,'M65 0 H130 V285 H447 V0 H577 V700 H447 V415 H130 V700 H0 V0 H65')
draw('I',130,box(130))
draw('T',568,'M284 0 H349 V570 H568 V700 H0 V570 H219 V0 H284')
draw('L',478,'M225 0 H478 V130 H130 V700 H0 V0 H225')
draw('E',504,'M246 0 H504 V130 H130 V285 H459 V415 H130 V570 H500 V700 H0 V0 H246')
draw('F',488,'M65 0 H130 V275 H448 V405 H130 V570 H488 V700 H0 V0 H65')
draw('D',610,D['D'][1][0],'M130 130 V570 H264 C402 570 480 493 480 350 S402 130 264 130Z')
draw('P',548,D['P'][1][0],'M130 369 V570 H300 C376 570 418 535 418 470 S376 369 300 369Z')
draw('R',575,D['R'][1][0],'M130 384 V570 H289 C367 570 413 539 413 477 S367 384 289 384Z')
draw('B',563,D['B'][1][0],'M130 415 V570 H300 Q408 570 408 493 Q408 415 300 415Z','M130 130 V285 H319 Q433 285 433 207 Q433 130 319 130Z')
draw('U',582,'M291 -12 C471 -12 582 95 582 278 V700 H452 V278 C452 176 393 118 291 118 S130 176 130 278 V700 H0 V278 C0 95 111 -12 291 -12')
draw('J',469,'M234 -12 Q469 -12 469 229 V700 H339 V228 Q339 118 234 118 Q130 118 130 228 V258 H0 V228 Q0 -12 234 -12')
draw('O',724,oval(0,-12,724,724),oval(130,118,464,464,True))
draw('o',542,oval(0,-11,542,542),oval(130,119,282,282,True))
for c in 'abdpq':
 draw(c,542,D[c][1][0],oval(130,119,282,282,True))
draw('g',542,D['g'][1][0].replace('-105','-94').replace('146 -84','146 -89').replace('123 -42 H0','115 -65 H0').replace('-218','-224'),oval(130,132,282,269,True))
draw('j',247,'M65 -205 Q235 -205 235 -35 V520 H105 V-30 Q105 -75 60 -75 H0 V-205 H65',oval(93,605,154,154,True))
draw('f',335,'M149 0 H214 V367 H335 V497 H214 V549 Q214 600 274 600 H335 V730 H263 Q84 730 84 552 V497 H0 V367 H84 V0 H149')
draw('t',335,'M226 -6 H335 V124 H273 Q214 124 214 181 V367 H335 V497 H214 V668 H84 V497 H0 V367 H84 V154 Q84 -6 226 -6')
for c in 'hnm':
 draw(c,D[c][0],D[c][1][0].replace('413','401').replace(' 417 ',' 405 '))
draw('u',488,D['u'][1][0].replace('107','119'))
draw('e',528,'M270 -11 C396 -11 475 48 510 130 H373 C351 104 319 96 270 96 C198 96 143 144 131 219 H528 V260 C528 417 417 531 264 531 C111 531 0 417 0 260 C0 101 112 -11 270 -11','M134 343 C152 391 199 415 264 415 C330 415 379 389 394 343Z')
draw('Z',538,'M268 0 H538 V130 H173 L532 587 V700 H13 V570 H361 L0 112 V0 H268')
draw('z',435,'M218 0 H435 V130 H185 L430 418 V519 H9 V389 H247 L0 101 V0 H218')
draw('A',650,'M76 0 H152 L197 135 H451 L498 0 H650 L405 700 H247 L0 0 H76','M241 277 L324 539 L407 277Z')
draw('V',633,'M316 0 H395 L633 700 H483 L317 189 L150 700 H0 L237 0 H316')
draw('Y',622,'M311 0 H376 V267 L622 700 H473 L311 407 L149 700 H0 L246 267 V0 H311')
draw('W',914,'M260 0 H335 L457 471 L579 0 H732 L914 700 H777 L652 197 L520 700 H394 L262 197 L137 700 H0 L182 0 H260')
draw('v',494,'M247 0 H326 L494 519 H357 L247 166 L137 519 H0 L168 0 H247')
draw('w',740,'M210 0 H284 L370 328 L456 0 H600 L740 519 H606 L525 188 L433 519 H307 L215 188 L134 519 H0 L140 0 H210')
draw('s',458,'M231 -11 C370 -11 458 55 458 158 C458 248 402 292 286 316 L200 334 Q141 346 141 379 Q141 426 225 426 Q305 426 314 368 H444 Q432 531 226 531 C99 531 13 468 13 370 C13 277 78 234 176 213 L261 195 Q330 181 330 147 Q330 94 232 94 Q141 94 130 164 H0 Q9 -11 231 -11')
def edges(s):
 p=RecordingPen();parse_path(s,p);L=[]
 for t,v in p.value:
  if not v:continue
  z=complex(*v[-1])
  if t=='moveTo':start=z
  else:L.append([prev,z,v[:-1]])
  prev=z
 if prev!=start:L.append([prev,start,()])
 if not L[0][2] and not L[-1][2] and (L[0][1]-start).imag==(L[-1][0]-start).imag==0:
  L[0][0]=L.pop()[0]
 return L
# Exposed end segments, indexed in each drawing's outer contour
cuts={s[0]:list(map(int,s[1:].split(','))) for s in """
A0,4 C1,6 E1,5,9 F0,3,7 G3,9 H0,4,6,10 I0,2 J2,7 K0,4,7,10 L1,4 M0,6 N0,5 P0 Q2 R0,4 S6,14 T0,3,5 U2,7 V2,5 W5,11 X0,3,6,9 Y0,3,6 Z1,6
a2,4 b4,6 c1,6 d4,6 e1 f0,3,8,13 g2,11 h0,5,10 i0,2 j2,6 k0,4,7,10 l0,2 m0,5,10,17 n0,5,10 p0,7 q0,7 r0,4,7 s6,14 t1,6,9,12 u2,4,9 v2,5 w5,11 x0,3,6,9 y2,5,9 z1,6
10,4 21 310 40,3 55 70,4 +0,3,6,9 /0,2 £1,5,9,13
""".split()}
draw('S',550,'M283 -12 C443 -12 550 81 550 201 C550 309 475 378 291 424 C186 450 152 474 152 514 C152 555 207 582 271 582 C336 582 383 550 394 499 H528 C513 618 409 712 271 712 C131 712 22 632 22 508 C22 402 98 336 254 296 C374 265 420 240 420 196 C420 150 357 118 283 118 C200 118 146 157 133 212 H0 C12 95 126 -12 283 -12')
cuts['S']=[5,12]

from lower import revise
revise(draw,oval,box,flip,D,cuts)

# The short head on g turns with the corresponding terminal on q.
cuts['g']=[2]
cuts['u']=cuts['n']
detail_names={}
for key,postname,label,width,ends in families.new:
 draw(key,width,*families.modules[key].design(key,400))
 cuts[key]=ends
 detail_names[key]=postname
def unit(z):return z/abs(z) if z else 0j
def dot(a,b):return (a.conjugate()*b).real
# Endpoint of the shoulder or bowl meeting a vertical stem. Values
# are the segment index and which of its ends meets the stem.
joins={'b':{2:1,8:0},'d':{2:1,8:0},
       'p':{2:0,5:1},'q':{2:0,5:1},'g':{4:0,7:1},
       'h':{8:1},'n':{8:1},'u':{0:1},'m':{15:1},'r':{5:1}}
def bowl_join(start,peak,amount,backwards,c,i):
 # Construct one unbroken circular arc ending at the vertical.
 # Its radius comes from horizontal reach and the join depth.
 dx=peak.real-start.real
 dy=peak.imag-start.imag
 reach,depth=abs(dx),abs(dy)
 rho=(reach*reach+depth*depth)/(2*depth)
 sweep=2*math.atan2(depth,reach)
 def pt(t):
  theta=(1-t)*sweep
  return peak-math.copysign(rho*math.sin(theta),dx)-1j*math.copysign(rho*(1-math.cos(theta)),dy)
 n=6
 result=[]
 for k in range(n):
  p,q=pt(k/n),pt((k+1)/n)
  result.append((p,2*pt((k+.5)/n)-(p+q)/2,q))
 if backwards:result=[(b,v,a) for a,v,b in reversed(result)]
 return result
# Terminals that finish a curved stroke or a hook. The index identifies
# the cut face in each outer contour. Straight stems keep their own width.
curved_ends={
 'C':(1,6),'G':(9,),'J':(7,),'S':(5,12),
 'a':(6,),'c':(1,6),'e':(1,),'f':(8,),'g':(11,),
 'j':(6,),'r':(4,),'s':(5,12),'t':(1,),
 '1':(4,),'7':(0,),
 '£':(9,)
}
studyholes=families.holes
morecuts=families.extra_cuts
def bowl_spline(span,n=8):
 # Only the ends are explicit on-curve points. Use the same number of
 # quadratic handles across all masters, preserving both end tangents.
 a,b,c,d=span
 def at(t):
  u=1-t
  return a*u**3+3*b*u*u*t+3*c*u*t*t+d*t**3
 def velocity(t):
  u=1-t
  return 3*((b-a)*u*u+2*(c-b)*u*t+(d-c)*t*t)
 for i in range(n):
  lo,hi=i/n,(i+1)/n
  p=at(lo)+velocity(lo)/(2*n)
  q=at(hi)-velocity(hi)/(2*n)
  yield p+(q-p)*i/(n-1)
 yield d

def outline(pen,c,j,path,w,angle,pad,cubic=False):
 module,custom=drawing(c,w,angle)

 if custom:path=custom[j]
 L=edges(path)
 if c in ('a','o','c','e','s') and w<=400:
  bowls.open_arcs(c,j,L,w)
 if module is not shoulder:shoulders12.revise(c,j,L,w)
 figures.smooth_arcs(c,j,L,w)
 inner=(j>0 and (c in 'ABDOPQRabdegopq04689&#')) or (c=='%' and j in [1,3]) or (c,j) in studyholes
 ccw=sum((a.conjugate()*b).imag for a,b,v in L)>0
 if ccw!=inner:Lrev=True
 else:Lrev=False
 correction=9 if c in 'K' else 7 if c in 'AVX' else 5 if c=='Q' else 4 if c=='M' else 6 if c=='N' else 0
 if (c in 'ij' and j==1) or c in '.:' or (c in '!?' and j==0):
  # Tangent-continuous circular arcs, invariant under terminal rotation.
  cx={'i':77,'j':170,'?':234}.get(c,75)+pad
  cy=702 if c in 'ij' else 452 if c==':' and j else 68
  r=(77 if c in 'ij' else 75)+(w-600)*.074
  def arc(t,scale=1):
   return round(8*(cx+r*scale*math.cos(t))),round(8*(cy+r*scale*math.sin(t)))
# Just before step=math.pi/8 in outline's circular arc branch.
  if c in 'ij':
   # Symmetric 16-segment quadratic spline. Adjacent curves share
   # an implicit midpoint, preventing tangential discontinuities.
   a,b,m,n={200:(379,76,321,215),400:(498,98,423,281),600:(616,122,523,348),800:(734,146,622,416)}[w]
   octants=[complex(a,-b),complex(m,-n),complex(n,-m),complex(b,-a)]
   controls=[v*(-1j)**quarter for quarter in range(4) for v in octants]
   xy=lambda v:(int(8*cx+v.real),int(8*cy+v.imag))
   base=xy(complex(a,0))
   pen.moveTo(base)
   pen.qCurveTo(*(list(map(xy,controls))+[base]))
   pen.closePath()
   return
  step=math.pi/8
  pen.moveTo(arc(0))
  for n in range(16):
   pen.qCurveTo(arc(-(n+.5)*step,1/math.cos(step/2)),arc(-(n+1)*step))
  pen.closePath()
  return
 radius=(w-600)*.074-correction
 if c in 'se':radius-=max(0,w-450)*.014
 sign=1 if ccw!=inner else -1
 # Offset normals at joins and along curves
 nodes=[]
 for i,(a,b,v) in enumerate(L):
  x,_,prev=L[i-1]
  u=unit(a-(complex(*prev[-1]) if prev else x))
  t=unit((complex(*v[0]) if v else b)-a)
  n=-1j*unit(u+t)*sign
  nodes.append(a+n*radius*min(2,2/max(.1,abs(u+t))))
 # Preserve vertical stems at acute joins.
 for i,(a,b,v) in enumerate(L):
  if not v and a.real==b.real:
   x=a.real+unit(b-a).imag*radius*sign
   for z in (i,(i+1)%len(L)):nodes[z]=complex(x,nodes[z].imag)
 targets=joins.get(c,{}) if j==0 else {}
 for edge,end in targets.items():
  idx=(edge+end)%len(L)
  other=nodes[(edge+1-end)%len(L)]
  polarity=1 if other.imag>nodes[idx].imag else -1
  # Fix depth independently of the acute corner's miter length.
  reach=abs(other.real-nodes[idx].real)
  depth=max(69,.405*reach) if c not in 'hnmru' else max(69,.49*reach)
  if c=='g' and edge==7:depth=70-radius*.26
  nodes[idx]=complex(nodes[idx].real,other.imag-polarity*depth)
 if custom:
  correction=radius=0
  nodes=[a for a,b,v in L]
  targets={}
 elif hasattr(module,'revise'):module.revise(c,j,L,w,nodes)
 slopes={}
 delta=[0j]*len(L)
 if j==0 or (c,j) in morecuts:
  if c=='a' and not custom:
   # Open the aperture in the bold master without changing the cut slope.
   rise=max(0,w-400)*.044
   nodes[6]+=1j*rise
   nodes[7]+=1j*rise
  for i in (cuts.get(c,[]) if j==0 else morecuts[c,j]):
   # The axis applies to straight strokes only, even on mixed letters.
   if i in curved_ends.get(c,()): continue
   k=(i+1)%len(L)
   e=nodes[k]-nodes[i]
   # Rotate the end line about its centre. Intersect both stem edges
   # with that line, extending one side and trimming its partner.
   # Reflect the short terminals. Keep the long ends of b and q
   # on the same slope as the rest of the lowercase.
   reverse=((c,i) in (('b',6),('q',7),('g',2)) or c=='X.truss' and i in (0,7) or c in 'Xx' and i in (0,6) or c in ('K','k','K.strut') and i==7 or c in ('A','A.span') and i==0 or c in 'VvWwYy' and i in (2,3,5) and L[i][0].real>300)
   slope=math.tan(math.radians(angle))*(-1 if reverse else 1)
   slopes[i]=slope
   centre=(nodes[i]+nodes[k])/2
   axis=unit(e)*(1+1j*slope)
   for idx,adj in [(i,i-1),(k,k)]:
    a,b,v=L[adj]
    direction=unit(b-a) if not v else unit(e)*1j
    move=dot(centre-nodes[idx],axis*1j)/dot(direction,axis*1j)
    delta[idx]=direction*move
 place=optical.aligned(c,j,w,angle,nodes,delta,slopes,correction)
 if c=='G' and w==800:
  # Only the two straight-line corners at the top of the Black bar
  # move. Intersect the lowered edge with its existing end cut so the
  # entire cut stays on its original line, at every angle setting.
  right,tip,foot=[nodes[n]+delta[n] for n in (2,3,4)]
  a,b=place(tip),place(foot)
  changed={right:place(right)-16j,tip:a+(b-a)*16/(a-b).imag}
  projection=place
  place=lambda z:changed[z] if z in changed else projection(z)
 def xy(z):
  return round(8*(z.real+pad)),round(8*z.imag)
 if c in ('b','d','p','q') or c in figures.roundfig.digits:
  pts=[place(z+d) for z,d in zip(nodes,delta)]
  spans=[(pts[i],*(complex(*h) for h in v),pts[(i+1)%len(L)]) for i,(_,_,v) in enumerate(L)]
  if Lrev:spans=[s[::-1] for s in spans[::-1]]
  pen.moveTo(xy(spans[0][0]))
  for span in spans:
   if len(span)==2:pen.lineTo(xy(span[-1]))
   elif cubic:pen.curveTo(*map(xy,span[1:]))
   else:pen.qCurveTo(*map(xy,bowl_spline(span)))
  pen.closePath()
  return
 segments=[]
 for i,(a,b,v) in enumerate(L):
  first=nodes[i]+delta[i];last=nodes[(i+1)%len(L)]+delta[(i+1)%len(L)]
  if i in targets:
   backwards=targets[i]
   start,peak=(last,first) if backwards else (first,last)
   segments.extend(tuple(map(place,s)) for s in bowl_join(start,peak,radius,backwards,c,i))
   continue
  if not v:segments.append((place(first),None,place(last)));continue
  ctrl=[a]+[complex(*x) for x in v]+[b]
  def point(t):
   if t==0:return first
   if t==1:return last
   pts=ctrl
   while len(pts)>2:pts=[x*(1-t)+y*t for x,y in zip(pts,pts[1:])]
   return pts[0]*(1-t)+pts[1]*t-1j*unit(pts[1]-pts[0])*radius*sign+delta[i]*(1-t)**2+delta[(i+1)%len(L)]*t*t
  # Fit quadratic segments with corrected corner offsets.
  def curve(t):
   z=caps12.correct(c,j,i,w,t,ctrl,point(t))
   if t==0 or t==1:return z
   return z+(nodes[i]-a+1j*unit(ctrl[1]-a)*radius*sign)*(1-t)**2+(nodes[(i+1)%len(L)]-b+1j*unit(b-ctrl[-2])*radius*sign)*t*t
  curve=optical.flow(c,place,curve,ctrl)
  for n in range(6):
   start=curve(n/6);end=curve((n+1)/6)
   segments.append((start,2*curve((n+.5)/6)-(start+end)/2,end))
 if c=='A.span' and j==0:module.soften(segments)
 if Lrev:segments=[(b,v,a) for a,v,b in reversed(segments)]
 pen.moveTo(xy(segments[0][0]))
 controls=[]
 for i,(a,v,b) in enumerate(segments):
  if c=='G' and i==6:
   # Pin the start of the top quadrant to the same vertical tangent.
   pen.qCurveTo((xy(a)[0],xy(v)[1]),xy(b))
  elif c=='G' and (i<6 or i>=len(segments)-6):
   # The two lower quadrants meet at the bottom of the reversed contour.
   # Use implied joins within each arc. Pin the two bottom handles to the
   # overshoot and both side handles to the verticals after grid rounding.
   x,y=xy(v)
   if i==0 or i==len(segments)-1:y=xy(segments[0][0])[1]
   if i==5:x=xy(b)[0]
   if i==len(segments)-6:x=xy(a)[0]
   controls.append((x,y))
   if i==5:
    x0,y0=xy(segments[0][0])
    left_curvature=(controls[1][1]-y0)/(x0-controls[0][0])**2
   if i==len(segments)-1:
    # At a horizontal extremum the curvature of a quadratic with
    # implied joins is proportional to its rise / handle length squared.
    controls[-2]=(controls[-2][0],round(y0+left_curvature*(x-x0)**2))
   if i in (5,len(segments)-1):
    pen.qCurveTo(*controls,xy(b))
    controls=[]
  elif v is not None and c=='A.span' and j==0:
   # Keep the arch tangent after conversion to the TrueType grid.
   controls.append(xy(v))
   if segments[i+1][1] is None or abs(b.real-325)<.0001:
    pen.qCurveTo(*controls,xy(b))
    controls=[]
  elif v is not None:pen.qCurveTo(xy(v),xy(b))
  elif i<len(segments)-1:pen.lineTo(xy(b))
 pen.closePath()
def name(c):return detail_names[c] if c in detail_names else 'uni%04X'%ord(c)
# These outlines already include both sidebearings and optical corrections.
for character in marks.modules:
 width,parts,_=marks.design(character,400,28)
 draw(character,width,*parts)

# Open the two notches at the upright and taper each diagonal into the
# fork. Only four inner points move. Keep the arm and leg tips, cut angles,
# outer extents and vertical stem exactly as drawn.
def ease_k(gl,weight,scale=1):
 assert gl.endPtsOfContours==[11]
 strength={300:0,400:0.5,700:1,900:.875}[weight]*scale
 for i,dx,dy in [(3,0,-7),(6,-7,0),(9,2,6),(10,0,11)]:
  x,y=gl.coordinates[i]
  gl.coordinates[i]=(x+round(8*strength*dx),y+round(8*strength*dy))

def master(weight,g,edition='Default',rounds=True,kerning59=True,revised_k=True,upright_y=True,byker=True,lover=True,caps62=True,diagonals64=True,shortlist65=True,stems66=True):
 family=families.editions[edition]+' VF'
 psfamily=family.replace(' ','')
 title,w=styles[weight]
 fb=FontBuilder(8000,isTTF=True)
 glyphs={};metrics={}
 for c,(width,parts) in D.items():
  if c=='&':
   pen=TTGlyphPen(None)
   advance=loops.plot(pen,w,g)
   gl=pen.glyph()
   glyphs[name(c)]=gl
   metrics[name(c)]=(advance,min(x for x,y in gl.coordinates))
   continue
  if c in marks.modules:
   pen=TTGlyphPen(None)
   advance=markpen.plot(pen,marks.design(c,w,g,edition))
   gl=pen.glyph()
   glyphs[name(c)]=gl
   metrics[name(c)]=(advance,min(x for x,y in gl.coordinates))
   continue
  width+=bowls.widen(c,w)
  pad,right=bearings.get(c[0],(50,50))
  # Keep clearances consistent as stems expand.
  adjust=round((w-450)*(.052 if w>=450 else .066))
  pad+=adjust;right+=adjust
  # Leave room for extending ends at heavier weights.
  extra=round(max(0,w-400)*.028)
  if c[0] in 'ftrTLFPZ74':right+=extra
  if c[0] in 'T1ZzftCOj4':pad+=extra
  if c=='g':pad+=extra
  if c=='f':right+=extra
  if c in families.modules:pad,right=families.balance(c,w,pad,right)
  pen=TTGlyphPen(None, outputImpliedClosingLine=c not in 'bpdq0235689')
  if c=='T' and edition=='Bridge':crown.plot(pen,w,g,pad)
  else:
   for j,part in enumerate(parts):outline(pen,c,j,part,w,g,pad)
  gl=pen.glyph();glyphs[name(c)]=gl
  if c=='k' and revised_k:ease_k(gl,weight)
  if c=='S':insideS72.adjust(gl.coordinates, weight)
  if c in ('J','B','R'):
   counters70.adjust(c,gl.coordinates,weight)
   if c=='B':outer71.adjust(c,gl.coordinates,weight)
  if c in ('?','£'):
   markcurves70.adjust(c,gl.coordinates,weight)
  # Translate entire outlines in integer font units, after rounding the
  # curves, so all control points keep exactly the same relative positions.
  if rounds and c in round_sides:
   dl,dr=round_sides[c]
   gl.coordinates.translate((-8*dl,0))
   pad-=dl
   right-=dr
  metrics[name(c)]=(8*(width+pad+right),min(x for x,y in gl.coordinates))
 # Store the default outlines in the encoded glyphs. Applications without
 # OpenType support see the correct H, A, K, I and X in both families.
 for base,alternate in families.selected(edition).items():
  a,b=name(base),name(alternate)
  for table in (glyphs,metrics):
   table[a],table[b]=table[b],table[a]
 glyphs['.notdef']=glyphs[name('X')];metrics['.notdef']=metrics[name('X')]
 glyphs['space']=TTGlyphPen(None, outputImpliedClosingLine=True).glyph();metrics['space']=(2128,0)
 fb.setupGlyphOrder(['.notdef','space']+list(map(name,D)))
 fb.setupCharacterMap({**{ord(c):name(c) for c in D if len(c)==1},32:'space',160:'space'})
 fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=6800,descent=-2080)
 fb.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family+' Regular',psName=psfamily+'-Regular',uniqueFontIdentifier=psfamily+'-1.054',version='Version 1.054'))
 fb.setupOS2(sTypoAscender=6800,sTypoDescender=-2080,usWinAscent=6800,usWinDescent=2080,sxHeight=4064,sCapHeight=5600,usWeightClass=weight)
 fb.setupPost();fb.setupMaxp()
 allpairs=positioning(w,g,edition,rounds,kerning59,upright_y,byker,lover,caps62,diagonals64,shortlist65,stems66)
 optional=families.features(name,edition)
 addOpenTypeFeaturesFromString(fb.font,optional+'feature kern {'+''.join(f'pos {name(a)} {name(b)} {round(8*v)};' for (a,b),v in sorted(allpairs.items()))+'} kern;')
 return fb.font
def build_family(edition,rounds=True,kerning59=True,revised_k=True,upright_y=True,byker=True,lover=True,caps62=True,diagonals64=True,shortlist65=True,stems66=True):
 family=families.editions[edition]+' VF'
 prefix=families.editions[edition].replace(' ','')
 doc=DesignSpaceDocument()
 for tag,n,lo,d,hi in [('wght','Weight',300,400,900),('TCUT','Mitre',0,28,28)]:
  doc.addAxisDescriptor(name=n,tag=tag,minimum=lo,default=d,maximum=hi)
 for w in [400,300,700,900]:
  for g in (*range(0,25,3),26,28):
   src=doc.addSourceDescriptor(name=f'Tynecut{w}-{g}',location={'Weight':w,'Mitre':g})
   src.font=master(w,g,edition,rounds,kerning59,revised_k,upright_y,byker,lover,caps62,diagonals64,shortlist65,stems66)
 for w,(n,_) in styles.items():
  doc.addInstanceDescriptor(familyName=family,styleName=n,location={'Weight':w,'Mitre':28})
 font=build(doc,optimize=False)[0]
 # Named weight instances share the same terminal axis.
 from fontTools.otlLib.builder import buildStatTable
 buildStatTable(font,[
   dict(tag='wght',name='Weight',values=[dict(value=w,name=n,flags=2 if w==400 else 0) for w,(n,_) in styles.items()]),
   dict(tag='TCUT',name='Mitre',values=[dict(value=0,name='Straight'),dict(value=28,name='Tyne 1928',flags=2)])
 ])
 font['head'].fontRevision=1.054
 if not revised_k:
  font.save(prefix+'-VF-prior.ttf')
  return
 if not stems66:
  font.save(prefix+'-VF-stems.ttf')
  return
 if not shortlist65:
  font.save(prefix+'-VF-shortlist.ttf')
  return
 if not diagonals64:
  font.save(prefix+'-VF-diagonals.ttf')
  return
 if not caps62:
  font.save(prefix+'-VF-caps.ttf')
  return
 if not lover:
  font.save(prefix+'-VF-lover.ttf')
  return
 if not byker:
  font.save(prefix+'-VF-byker.ttf')
  return
 if not upright_y:
  font.save(prefix+'-VF-upright.ttf')
  return
 if not kerning59:
  font.save(prefix+'-VF-earlier.ttf')
  return
 if not rounds:
  font.save(prefix+'-VF-wider.ttf')
  return
 font.save(prefix+'-VF.ttf')
 font.flavor='woff2';font.save(prefix+'-VF.woff2')

if __name__=="__main__":
 for edition in families.editions:
  build_family(edition)
  build_family(edition,rounds=False)
  build_family(edition,kerning59=False)
  build_family(edition,upright_y=False)
  build_family(edition,byker=False)
  build_family(edition,lover=False)
  build_family(edition,caps62=False)
  build_family(edition,diagonals64=False)
  build_family(edition,shortlist65=False)
  build_family(edition,stems66=False)
  build_family(edition,revised_k=False)
