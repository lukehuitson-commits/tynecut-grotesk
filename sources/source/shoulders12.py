"""Smooth the thickness of rising shoulders and small hooks, keeping ends and tangents."""
# Handle lengths along the existing tangents. Each row is Light, Regular, Bold, Black.
_arms={
    'n':{3:((76,88),(70,83),(64,75),(64,75)),
         7:((108,94),(110,90),(108,84),(108,84))},
    'm':{3:((75,88),(70,83),(62,70),(62,70)),
         8:((75,88),(70,83),(62,70),(62,70)),
         12:((108,94),(108,87),(103,80),(103,80)),
         14:((60,70),(55,65),(52,49),(52,49))},
    'j':{0:((100,106),)*4},
    't':{15:((84,81),)*4},
    'f':{10:((107,104),)*4},
}
def revise(c,j,L,w):
    if j:return
    key='n' if c in ('h','u') else c
    # Both inside curves in m share a profile. Move the saddle a little
    # down and left to keep the first shoulder as light as the second.
    if c=='m':
        offset=(1+1j,4+5j,6+8j,8+13j)[w//200-1]
        L[13][1]-=offset
        L[14][0]-=offset
    for idx,rows in _arms.get(key,{}).items():
        x,y=rows[w//200-1]
        a,b,controls=L[idx+(4 if c=='u' else 0)]
        p,q=map(lambda z:complex(*z),controls)
        p=a+(p-a)*x/abs(p-a)
        q=b+(q-b)*y/abs(q-b)
        L[idx+(4 if c=='u' else 0)][2]=((p.real,p.imag),(q.real,q.imag))
