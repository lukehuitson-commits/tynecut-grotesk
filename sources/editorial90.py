"""Section and paragraph signs, 8000 UPM. The section follows the free S."""
from math import radians, tan

CHARS='§¶'
ANGULAR='¶'

def _path(pen,point,start,spans):
    """Cubic designs, converted to a fixed eight quadratic handles per arc."""
    pen.moveTo(point(*start))
    a=complex(*start)
    for span in spans:
        if len(span)==2:
            a=complex(*span)
            pen.lineTo(point(*span))
            continue
        b,c,d=(complex(*v) for v in span)
        def sample(t):
            u=1-t
            return (u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d,
                    3*(u*u*(b-a)+2*u*t*(c-b)+t*t*(d-c)))
        handles=[]
        for j in range(8):
            p,v=sample(j/8)
            q,w=sample((j+1)/8)
            knot=(p+v/16)*(1-j/7)+(q-w/16)*j/7
            handles.append(point(knot.real,knot.imag))
        pen.qCurveTo(*handles,point(d.real,d.imag))
        a=d
    pen.closePath()

def _double(pen,point,start,half):
    def reverse(v):
        return tuple(-x for x in v)
    other=[reverse(span) if len(span)==2 else tuple(reverse(v) for v in span)
           for span in half]
    _path(pen,point,start,half+other)

def _section(m,pen,stem,fine):
    # A narrower S with a shared diagonal counter. The openings are slightly
    # taller at the text master. The outer tips stay level, just like S.
    amount=(stem-566)/710
    adv=m.width('S')-184
    mid=2304
    def point(x,y):
        return adv/2+x+m.lean*(mid-2032+.82*y),mid+y
    big=1810+346*amount
    radius=big-114
    ink=stem*(.966-.126*amount)-24*fine
    inside=radius-ink
    peak=3392
    high=peak-.94*ink
    terminal=2170-234*amount+42*fine
    turn=2130-112*amount
    diag=1120+286*amount+26*fine
    joint=1140+118*amount
    half=[
        ((.548*radius,peak),(.912*radius,peak-.352*(peak-terminal)),(radius,terminal)),
        (radius-ink,terminal),
        ((.865*inside,terminal+.65*(high-terminal)),(.515*inside,high),(0,high)),
        ((-.60*inside,high),(-inside,turn+.57*(high-turn)),(-inside,turn)),
        ((-inside,turn-.50*(turn-diag)),(-.67*inside,diag+.24*inside),(0,diag)),
        ((.618*big,diag-.222*big),(big,diag*.535),(big,-142)),
        ((big,-596),(.904*big,-967),(.666*big,-joint)),
        ((.902*radius,-joint-214),(radius,-turn+.376*(turn-joint)),(radius,-turn)),
        ((radius,-turn-.614*(peak-turn)),(.579*radius,-peak),(0,-peak))
    ]
    _double(pen,point,(0,peak),half)
    small=big-ink
    low=diag-1.045*ink
    tip=.676*small
    top=low+.365*tip
    hole=[
        ((-.905*small,top-.188*small),(-small,.527*top),(-small,162)),
        ((-small,162-.518*(162+low)),(-.640*small,-low+.23*small),(0,-low)),
        ((.24*small,-low-.0864*small),(.478*small,-top+.096*small),(tip,-top))
    ]
    _double(pen,point,(-tip,top),hole)
    return adv

def _pilcrow(m,pen,stem,fine):
    # Two parallel verticals with the stem cuts of I and a continuous
    # horizontal bar extending past the second stem.
    amount=(stem-566)/710
    ink=stem*(.945-.106*amount)
    bar=ink*.936
    top=5600
    low=2016-240*amount
    centre=(top+low)/2
    radius=(top-low)/2
    left=330-50*amount+106*fine
    x1=left+radius+ink*.12
    x2=x1+ink+1056-116*amount+60*fine
    edge=x2+ink+58+.588*ink
    tangent=tan(radians(m.angle))
    foot=-1176-96*min(1,m.angle/18)
    rise=ink*tangent/(1-m.lean*tangent)
    def point(x,y):return x+m.lean*(y-2032),y
    _path(pen,point,(left+radius,top),[
        (edge-bar*tangent,top),(edge,top-bar),(x2+ink,top-bar),
        (x2+ink,foot+rise),(x2,foot),(x2,top-bar),(x1+ink,top-bar),
        (x1+ink,foot+rise),(x1,foot),(x1,low),(left+radius,low),
        ((left+.447715*radius,low),(left,centre-.552285*radius),(left,centre)),
        ((left,centre+.552285*radius),(left+.447715*radius,top),(left+radius,top))
    ])
    return edge+302-42*amount+124*fine

def draw(c,m,pen):
    # Exact cap I widths. Measuring the sheared I at every angle would
    # introduce fractional width drift as the tips land on the TT grid.
    knots=((300,566),(350,685),(500,804),(700,1040),(900,1276))
    stem=next(a+(b-a)*(m.w-u)/(v-u) for (u,a),(v,b) in zip(knots,knots[1:])
              if u<=m.w<=v)
    fine=(15-m.opsz)/7.5
    if c=='§':return _section(m,pen,stem,fine)
    if c=='¶':return _pilcrow(m,pen,stem,fine)
    raise ValueError(c)
