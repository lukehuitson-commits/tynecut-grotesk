# Sidebearings in 1000-em units before weight expansion.
bearings={}
for letters,left,right in [
 ('HINM',48,48),('B',48,31),('D',48,27),('E',48,34),('F',48,20),
 ('K',48,12),('L',48,15),('P',48,26),('R',48,20),('U',43,43),
 ('CGOQ',28,28),('S',32,32),('J',19,43),('AVWY',19,19),('T',17,17),
 ('X',20,20),('Z',26,26),('adgq',31,45),('bp',45,31),
 ('ceo',31,31),('hmnu',45,45),('i',34,34),('l',46,46),('j',8,34),
 ('k',45,12),('r',45,15),('s',32,32),('ft',18,18),('vwxy',21,21),
 ('z',29,29),('0235689',35,35),('47',24,24),('1',39,50)]:
 for c in letters:bearings[c]=(left,right)
# Reduce only the curved sides in the display master. In 1/1000 em.
# The Q tail, facing stems and outer edges of U stay where they were.
round_sides={
 'O':(6,6),'C':(6,6),'G':(6,4),'Q':(6,0),'D':(0,6),
 'P':(0,4),'B':(0,4),'S':(2,2),
 'o':(4,4),'c':(4,3),'e':(4,3),'a':(2,0),'s':(2,2),
 'd':(4,0),'g':(4,0),'q':(4,0),'b':(0,4),'p':(0,4),
 **{c:(3,3) for c in '0689'}
}
pairs={}
def kern(left,right,value):
 for a in left:
  for b in right:pairs[a,b]=value
# Capitals. Give the open diagonal combinations room to interlock.
roundcaps='CGOQ'
bowls='acdegoq'
quotes='"“”‘’\''
dash='-–—'
stops='.,…'
kern('A','V',-167); kern('V','A',-167)
kern('A','W',-118); kern('W','A',-118)
kern('A','Y',-165); kern('Y','A',-165)
kern('A','T',-132); kern('T','A',-123)
kern('A',roundcaps,-48); kern('DO','A',-45)
kern('A','U',-15); kern('U','A',-15)
kern('A','S',-15); kern('S','A',-14); kern('C','A',-21)
kern('A','vy',-99); kern('A','w',-69)
kern('A','t',-36); kern('A','f',-21); kern('A','cdegoq',-27)
kern('A','a',-12); kern('A','u',-18)
kern('B','ATVWXY',-15)
kern('L','TVY',-142); kern('L','W',-105); kern('L',roundcaps,-49)
kern('L','U',-20); kern('L','vy',-69); kern('L','w',-48)
kern('L','cdegoq',-21); kern('L','a',-10)
kern('P','mnpru',-12); kern('P','vwy',-10)
kern('P','A',-101); kern('P',bowls+'s',-24)
kern('P','J',-63); kern('P','VY',-30); kern('P','TW',-18)
kern('F','A',-80); kern('F',roundcaps,-22)
kern('F',bowls+'s',-30); kern('F','mnpru',-19); kern('F','vwxy',-27)
kern('T',bowls+'s',-117); kern('T','mnpru',-97)
kern('T','vwxyz',-91); kern('T','J',-100)
kern('V',bowls+'s',-78); kern('V','mnpru',-46); kern('V','vwxyz',-26)
kern('W',bowls+'s',-58); kern('W','mnpru',-31); kern('W','vwxyz',-16)
kern('Y',bowls+'s',-135); kern('Y','mnpru',-82); kern('Y','vwxyz',-48)
kern('V','J',-82); kern('W','J',-65); kern('Y','J',-112)
kern('Y','ft',-32); kern('V','ft',-12)
for cap,amount,other in [('T',-41,-17),('V',-54,-28),('W',-41,-19),('Y',-85,-39)]:
 kern(cap,roundcaps,amount); kern('DO',cap,amount if cap!='Y' else -84)
 kern('CS',cap,other); kern(cap,'S',other)
 kern('GQ',cap,other)
kern('KX',roundcaps,-68); kern('DO','X',-52)
kern('KX','S',-34); kern('KX','cdegoq',-52)
kern('KX','a',-32); kern('KX','uvwy',-28)
kern('KXkx','xX',13)
kern('R',roundcaps,-19); kern('R',bowls,-22)
kern('R','T',-24); kern('R','VW',-31); kern('R','Y',-42)
kern('O','J',-10); kern('J','A',-14)
# Lowercase. The left projection of j is all below the baseline.
kern('adhlmn','j',-49); kern('bceos','j',-54)
kern('vwxyz','j',-32); kern('r','j',-45)
kern('FHJLPSVW','j',-33)
kern('r',bowls,-13); kern('r','vwy',9)
kern('f','ft',6); kern('f','i',12); kern('f',bowls,-12)
kern('t','cdegoq',-11); kern('t','a',-5)
kern('k','s',-18); kern('k','u',-9)
kern('kx','cdegoq',-58); kern('kx','a',-22)
kern('vy',bowls,-34); kern('w',bowls,-23)
kern('bop','vy',-36); kern('bop','x',-58); kern('bop','w',-22)
kern('e','vy',-29); kern('e','w',-19); kern('e','x',-40)
kern('c','vwyx',-16); kern('c',bowls,-9)
kern('ahmn','vy',-24); kern('ahmn','w',-16)
kern('z','cdegoq',-18); kern('bop','z',-18); kern('ec','z',-12)
kern('ahmn','ft',-10); kern('bceop','ft',-18); kern('s','vy',-12)
# Numerals and punctuation.
kern('1','1',-18); kern('2','4',-18); kern('035689','1',-12)
kern('4','1',-30); kern('4','7',-36); kern('7','4',-60)
kern('0','7',-17); kern('7','0',-23); kern('7','5',-22); kern('9','7',-12)
kern(stops,'7',-36); kern(stops,'1',-28); kern('7',stops,-65)
kern('0689',stops,-20); kern(stops,'0689',-16)
kern(quotes,'A',-95); kern('A',quotes,-95)
kern('L',quotes,-106); kern(quotes,'J',-88)
kern('bceonshmp',quotes,-36); kern('a',quotes,-22); kern('u',quotes,-15)
kern(quotes,bowls,-31); kern(quotes,'mr',-17); kern(quotes,'v',-12)
for cap,amount in [('T',-72),('VW',-42),('Y',-62)]:
 kern(cap,dash,amount); kern(dash,cap,amount)
kern('DO',stops,-23); kern('P',stops,-112); kern('F',stops,-97)
kern('T',stops,-104); kern('V',stops,-83); kern('W',stops,-65); kern('Y',stops,-100)
kern('r',stops,-64); kern('r',dash,-28)
kern('f',stops,-31); kern('vwy',stops,-57)
kern('bop',stops,-14); kern(stops,'vwy',-45); kern(stops,'TVWY',-79)

# Optical pairs for currencies and the raised mark in contractions.
kern('$','0345689',-16)
kern('€','03689',-20)
kern('€$','1',-28)
kern('€$','7',-12)
kern('£','1',-24); kern('$€','2',-16); kern('€','5',-12)
kern('4','%',-28); kern('7','6',-26); kern('7','38',-15)
kern("'",'s',-26); kern("'",'t',-6); kern('.,','’”',-36)
kern('’','s',-26)
kern('’','t',-14)
kern('‘“','T',-12)
kern('‘“','VW',-14)
kern('‘“','Y',-12)
kern('’”','.,…',-36)
kern('[',roundcaps,-14)
kern('DO',']',-14)

# Shared shapes and exceptions in running text.
kern('C','J',-15); kern('S','J',-13); kern('G','J',-7)
kern('J','J',-10); kern('C','OQCG',-12)
kern('S','OQCG',-6); kern('O','S',-7)
kern('T','j',-56); kern('Y','j',-49)
kern('k','j',-47); kern('f','j',-45)
kern('vwy','s',-16)
kern('A',dash,-25); kern(dash,'A',-25)
kern('ui','j',-52); kern('j','j',2)
kern('r','tf',15); kern('t','j',-47)
kern('f','+',7); kern('t','+',11)
kern('£','047',-12); kern('£','35689',-15)

# Open the tightest pairings progressively in the heavy part of the axis.
relief={'YY':15,'Rx':13,'YW':10,'WY':10,'j7':12,'t£':10,'jT':10,
        'kA':9,'kx':9,'tG':9,'i7':8,'77':8,'L2':7,'iT':7,'W7':6,
        '7T':6,'LZ':6,'yy':5,'vy':4,'yv':4,'Y7':5,'ww':2,'t+':10,'f+':4,
        'Ty':19,'Tv':19,'Tw':16,'Tr':13,'Tu':13,'Tn':13,'Tp':13,'Tm':13,'Tx':10,'Tz':10,'rf':4,'rt':4}
# Kerning for the face of each bowl next to an uppercase Y. Values in
# thousandths of an em, from Light to Black. Open C terminals, the R leg
# and the smaller upper bowls of B/P require their own clearances.
# These are final pair values, not adjustments added on top of other pairs.
y_pairs={
 'YO':(-106,-106,-104,-101), 'YC':(-104,-104,-102,-99),
 'YG':(-101,-101,-97,-93),   'YQ':(-105,-105,-101,-97),
 'OY':(-105,-105,-100,-97),  'DY':(-100,-100,-96,-92),
 'CY':(-65,-65,-62,-58),     'GY':(-69,-69,-65,-60),
 'QY':(-92,-92,-88,-83),     'BY':(-57,-57,-53,-49),
 'PY':(-52,-52,-48,-44),     'RY':(-67,-67,-61,-56),
 'Ya':(-144,-144,-142,-140),'Yc':(-151,-151,-148,-145),
 'Yd':(-153,-153,-150,-146),'Ye':(-151,-151,-148,-145),
 'Yg':(-153,-153,-151,-149),'Yo':(-154,-154,-151,-148),
 'Yq':(-153,-153,-150,-146),
 # Mixed-case pairs have no pre-existing adjustment. Leave a little more
 # separation at a change of case before a capital than after it.
 'bY':(-136,-136,-132,-125),'pY':(-136,-136,-132,-125),
 'oY':(-137,-137,-132,-125),'cY':(-109,-109,-104,-98),
 'eY':(-125,-125,-119,-113)
}
# Straight edges next to the capital Y. Columns give Light through Black
# in 1/1000 em. The first tuple is for square ends, the second for 28°.
# Keep the horizontal E tip clear of the Y at the heavy, square corner.
upright_y_pairs={
 'EY':((-24,-24,-20,-12),(-24,-24,-23,-20)),
 'HY':((-18,-18,-16,-14),(-18,-18,-17,-16)),
 'NY':((-18,-18,-16,-14),(-18,-18,-17,-16)),
 'MY':((-18,-18,-16,-14),(-18,-18,-17,-16)),
 'YH':((-16,-16,-15,-13),(-16,-16,-16,-15)),
 'YE':((-16,-16,-15,-13),(-16,-16,-16,-15)),
}
# Uppercase pairs in the Black master, in thousandths of an em.
# Leave all masters through Bold unchanged. The variable font interpolates
# from zero at Bold to the full adjustment at Black, including both K forms.
black_pairs={'YK':-18, 'KE':-26, 'ER':8}
lover_pairs={'LO':-24, 'VE':-16}
# Keep the overall width of STU unchanged as the T moves towards S.
caps_pairs={'KL':-24, 'ST':-12, 'TU':12}
def positioning(weight,angle=28,edition='Default',rounds=True,kerning59=True,upright_y=True,byker=True,lover=True,caps62=True,diagonals64=True,shortlist65=True,stems66=True):
 import families
 result=dict(pairs)
 if kerning59:
  for pair,values in y_pairs.items():
   result[tuple(pair)]=values[weight//200-1]
 if upright_y:
  index=weight//200-1
  for pair,(square,mitred) in upright_y_pairs.items():
   result[tuple(pair)]=square[index]+(mitred[index]-square[index])*angle/28
 # Adjust the underlying value so LO and ST keep their previous kerning as the starting point.
 for enabled,changes in ((byker,black_pairs),(lover,lover_pairs),(caps62,caps_pairs)):
  if enabled:
   for pair,amount in changes.items():
    key=tuple(pair)
    result[key]=result.get(key,0)+(amount if weight==800 else 0)
 # EV and VE have different facing contours. Use total values to keep
 # Black VE at its existing -16 and preserve the LOVER comparison.
 if diagonals64:
  result['E','V']=(-24,-24,-22,-20)[weight//200-1]
  if weight!=800 or lover:result['V','E']=-16
  # The Crown T projects further left. Its original clearance is needed
  # once the arch rises. At zero Mitre both families share the straight T.
  result['E','T']=-12*(max(0,1-angle/15) if edition=='Bridge' else 1)
  # Leave the narrow square-ended VY alone, then close the opening
  # progressively as the terminal cuts expose more background.
  result['V','Y']=-24*angle/28
 # Keep Return's crossbar clearance constant across the Mitre axis.
 for group,value in [('A',-39),('B',-12),('GDO',-6),('HIMN',-8),('KX',-36),
                     ('P',-17),('R',-23),('T',-12),('VY',-39),('W',-30)]:
  for ch in group:result[ch,'&']=value
 for group,value in [('A',-32),('BDHIKMNPRU',-18),('CGOQ',-15),('S',-26),
                     ('T',-38),('VY',-45),('W',-36),('X',-23)]:
  for ch in group:result['&',ch]=value
 # The curved T sits lower near its ends. Tighten only as the tips lift.
 tuck=1 if edition!='Bridge' else max(0,angle-21)/7
 for group,adjustment in [('mnpruvwxy',16),(bowls+'s',10)]:
  for ch in group:result['T',ch]-=adjustment*tuck
 for key,amount in relief.items():
  pair=tuple(key)
  result[pair]=result.get(pair,0)+round(amount*max(0,weight-400)/400)
 # Only facing uprights. The extra space interpolates above Bold.
 for left in 'adghilmnqu':
  for right in 'bhiklmnpru':
   pair=left,right
   result[pair]=result.get(pair,0)+12*max(0,weight-600)/200
 # An additional 13/1000 em opens only the facing d and b stems in Black.
 result['d','b']+=13*max(0,weight-600)/200
 if shortlist65:
  import refinements
  refinements.apply(result,angle,edition)
 if stems66:
  # Study 66 opens the t crossbar and foot beside three full-height stems.
  # Widths and sidebearings are unchanged. The comparison face omits this step.
  from refinements import t_stems
  for key,word,delta in t_stems:
   pair=tuple(key)
   result[pair]=result.get(pair,0)+delta
 # Study 73. The lower right of y leaves extra space before n in Black.
 # Internal master 800 is public wght 900. Include the zero-valued pair
 # in every lighter master so interpolation starts at Bold (wght 700).
 result['y','n'] = -12 if weight == 800 else 0
 # Study 74. Close the gap before h in Black, preserving the lighter masters.
 result['s','h'] = result.get(('s','h'),0) - (8 if weight == 800 else 0)
 # Retain the same kerning with opt-in capitals.
 for source,alt in [(k[0],k) for k in families.modules]:
  for (a,b),value in list(result.items()):
   if a==source: result[alt,b]=value
   if b==source: result[a,alt]=value
   if a==b==source:result[alt,alt]=value
 # Long terminals need a little extra clearance above the 24 degree master.
 # Apply it locally so the existing spacing stays fixed through 24 degrees.
 extension={('4','I.beam'):16,('L','z'):8,('T','G'):8,('W','T'):4,('f','+'):8,
            ('f','7'):8,('f','£'):12,('t','+'):8,('t','0'):4,('t','6'):4,
            ('t','£'):16,('z','2'):4,('z','f'):4,('z','t'):4}
 extension['t','Q']=8
 for pair,value in extension.items():
  result[pair]=result.get(pair,0)+round(value*max(0,weight-600)/200*max(0,angle-24)/4)
 # The level y terminal reaches further under the cut crossbars of f and t.
 # Values at the angle masters keep the extra space local to those pairs.
 gap=0
 if weight==600:gap=max(0,angle-24)
 if weight==800:gap=max(0,min(12,angle-12))*4/3+2*max(0,angle-24)
 result['y','t']=result['y','f']=gap
 result['y','z']=max(0,angle-24) if weight==800 else 0
 key=('f','T')
 result[key]=result.get(key,0)+round(max(0,1-abs(weight-400)/200)*max(0,angle-24))
 # Adjust clearances only where the new endpoints enter a neighbour's space.
 for pair in [('k','y'),('y','z'),('t','c')]:
  result[pair]=result.get(pair,0)+(1 if weight==800 else 0)
 for b in 'ft':
  result['y',b]+={600:3,800:4}.get(weight,0)*min(angle/12,1)
 for b in ('G','Q'):
  result['T',b]=result.get(('T',b),0)+(3 if weight==800 else 0)*min(1,max(0,(angle-21)/3))
 # Keep kerning attached to each physical outline after exchanging the
 # encoded and optional glyphs in each family.
 selected=families.selected(edition)
 swap={**selected,**{v:k for k,v in selected.items()}}
 result={(swap.get(l,l),swap.get(r,r)):v for (l,r),v in result.items()}
 if edition=='Bridge':
  import crown
  crown.space(result,weight,angle)
 # At the Black master a few mitred tips just clear their neighbours.
 # Restore space for these pairs only, interpolating from Bold and the
 # nearest shallow angle. The Crown T already has room on the right.
 if rounds and weight==800:
  def protect(keys,start,amount):
   correction=amount*max(0,angle-start)/(28-start)
   for pair in keys.split():
    key=tuple(pair)
    result[key]=result.get(key,0)+correction
  protect('Pf Pt t0',24,2)
  protect('fG tC tO',24,5)
  protect('tG',24,6)
  protect('tQ',15,6)
  protect('tc td to tq',24,4)
  # Study 74. Allow another 7/1000 em at the sharpest t tip beside e.
  protect('te',24,11)
  if edition=='Default':
   protect('TC TS',24,2)
   protect('TG',15,6)
   protect('TQ',21,6)
 return result

# Equalise full-height curved and straight sides to OP, without changing
# either side away from these pairs. Offsets in thousandths of an em.
# The standard I has full sides. Its Beam alternate projects at both ends.
def round_stem_pairs(edition):
 import families
 selected=families.selected(edition)
 swap={**selected,**{v:k for k,v in selected.items()}}
 def key(a,b):return swap.get(a,a),swap.get(b,b)
 # The insets of the drawings are independent of weight. Both H drawings
 # and both K drawings have identical facing stems. J and U curve away.
 result={}
 for a in ('H','H.camber','I','M','N'):
  for b in 'CGOQ':
   inset={'N':6,'M':4}.get(a,0)+(4 if b=='Q' else 0)
   # C and O have a protective left margin that increases past Regular.
   result[key(a,b)]=(-inset, b in 'CO')
 for a in 'OD':
  for b in (*'BDEFHIKLMNPR','H.camber','K.strut'):
   inset={'M':4,'N':6,'K':9}.get(b[0],0)
   result[key(a,b)]=((1 if a=='D' else 0)-inset,False)
 return result
