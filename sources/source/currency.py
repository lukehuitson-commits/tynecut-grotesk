"""Currency symbols. All coordinates are in 1/1000 em, y positive up."""
from math import radians,tan

def _at(points,t):
    a,b,c,d=points
    u=1-t
    return a*u**3+3*b*u*u*t+3*c*u*t*t+d*t**3

def _trim(points,edge,vertical=False):
    """Trim the curve at a vertical or horizontal line, keeping its tangent."""
    coord=(lambda z:z.real) if vertical else (lambda z:z.imag)
    a,b,c,d=points
    lo,hi=0,1
    side=coord(a)<edge
    assert side!=(coord(d)<edge)
    for _ in range(45):
        t=(lo+hi)/2
        if (coord(_at(points,t))<edge)==side:lo=t
        else:hi=t
    u=1-t
    p=a*u+b*t
    q=b*u+c*t
    r=c*u+d*t
    z=_at(points,t)
    return (a,p,p*u+q*t,z),(z,q*u+r*t,r,d)

def _path(segments):
    def point(p):return f'{p.real:.6f} {p.imag:.6f}'
    s='M'+point(segments[0][0])
    for curve in segments:
        s+=('C' if len(curve)==4 else 'L')+' '.join(map(point,curve[1:]))
    return s+'Z'

def _dollar(i,slope):
    # A continuous S. The two ends of the dollar stroke stop at its
    # outside to preserve the apertures in the two heavy cuts.
    W=(488,519,550,581)[i]
    t=(71,100,130,159)[i]
    bottom=(160,188,212,232)[i]
    top=(554,524,499,478)[i]
    b=W/2+8
    a=W/2-5
    p=complex(b,-12)
    q=complex(a,712)
    lo=(p,p-(147,151,157,162)[i],complex(12,(35,58,95,110)[i]),bottom*1j)
    hi=(q,q+(126,132,138,146)[i],complex(W-35,(650,635,618,612)[i]),complex(W-22,top))
    left=(20,21,22,23)[i]
    innerB=(178,187,196,205)[i]
    innerT=(535,524,514,504)[i]
    y0=(527,518,508,498)[i]
    y1=(184,193,201,209)[i]
    stem=(54,72,92,109)[i]
    l=(W-stem)/2
    r=l+stem
    low=(complex(W,y1),complex(W,81),p+160,p)
    high=(complex(left,y0),complex(left,(640,635,632,628)[i]),q-140,q)
    deep=-112
    highcut=812
    turn=stem*slope
    L=_trim(lo,l,True)[1];R=_trim(low,r,True)[0]
    U=_trim(high,l,True)[0];V=_trim(hi,r,True)[1]
    # Fit the spine to a common diagonal tangent on each side.
    ell=complex(t+5,bottom)
    base=complex(b,-12+t)
    mid=complex(W-t,innerB)
    u=complex(W/2-(16,17,21,25)[i],350-t/2+10)
    v=complex(W/2+(7,12,16,20)[i],350+t/2+9)
    h=complex(W-26-t,top)
    cap=complex(a,712-t)
    eye=complex(left+t,innerT)
    p0=complex(l,deep)
    p1=complex(r,deep+turn)
    p2=complex(l,highcut-turn)
    p3=complex(r,highcut)
    u1=complex(1,-.257)
    curves=[L,(L[-1],ell),
          (ell,ell+complex(13,-(54,51,55,52)[i]),base-(90,85,83,79)[i],base),
          (base,base+(85,81,74,69)[i],mid-(69,55,46,37)[i]*1j,mid),
          (mid,mid+(77,58,44,34)[i]*1j,u+(120,120,120,114)[i]*u1,u),
          (u,u-(160,161,156,157)[i]*u1,U[0]-106j,U[0]),U,
          (U[-1],p2),(p2,p3),(p3,V[0]),V,(V[-1],h),
          (h,h+complex(-11,(54,52,51,48)[i]),cap+65,cap),
          (cap,cap-64,eye+(60,50,41,31)[i]*1j,eye),
          (eye,eye-(73,55,40,32)[i]*1j,v-(102,105,105,100)[i]*u1,v),
          (v,v+(175,180,184,185)[i]*u1,R[0]+108j,R[0]),R,
          (R[-1],p1),(p1,p0),(p0,L[0])]
    return W+104,(_path([tuple(z+52 for z in s) for s in curves]),),()

def _euro(i,slope):
    # Reflect the upper C at the equator. Both bars share the cut on £.
    w=(71,101,132,156)[i]
    h=(70,97,123,144)[i]
    bar=(44,57,69,79)[i]
    gap=(69,63,57,50)[i]
    a=gap/2
    b=a+bar
    x=(128,131,135,139)[i]
    cx=x+(279,295,309,321)[i]
    end=cx+(250,269,286,304)[i]
    arm=(503,491,480,470)[i]-350
    k=.557
    top=complex(cx,362)
    inside=complex(cx,362-h)
    L=_trim((x,complex(x,k*362),top-(cx-x)*k,top),b)[1]
    R=_trim((inside,inside-(cx-x-w)*k,complex(x+w,k*(362-h)),x+w),b)[0]
    tip=complex(end,arm)
    tip2=tip-w-6
    dx=bar*slope*.5
    T=complex(52+bar*.266,a+bar/2)
    F=complex(cx+(102,92,85,78)[i],a+bar/2)
    def half(offset):
        shift=complex(offset,bar/2)
        A,B=T+shift,T-shift
        J,K=F+shift,F-shift
        return [(finish,B),(B,A),(A,L[0]),L,
                (top,top+(138,140,145,154)[i],tip+complex(-28,105),tip),
                (tip,tip2),(tip2,tip2+complex(-23,59),inside+80,inside),R,
                (R[-1],J),(J,K),(K,start)]
    start=complex(x+w,a)
    finish=complex(x,a)
    lower=[tuple(p.conjugate() for p in c[::-1]) for c in half(dx)[::-1]]
    parts=half(-dx)+[(start,start.conjugate())]+lower
    return round(end+52),(_path([tuple(z+350j for z in c) for c in parts]),),()

def design(c,w,angle):
    return {'€':_euro,'$':_dollar}[c](w//200-1,tan(radians(angle)))
