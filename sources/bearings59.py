"""Per-side extra spacing in thousandths of an em at 12–14 CSS px.
A round side needs less room than a vertical stem. The two sides of
asymmetric letters are specified independently. Pair kerning is retained.
"""
def build():
    table={}
    def add(letters,l,r):
        for c in letters:
            assert c not in table,c
            table[c]=(l,r)
    add('hnmu',17,17)
    add('il',19,19)
    add('o',2,2)
    add('ce',2,6)
    add('adgq',3,16)
    add('bp',16,3)
    add('r',17,7)
    add('j',6,16)
    add('k',16,7)
    add('s',4,4)
    add('ft',12,11)
    add('vwxy',6,6)
    add('z',8,8)
    add('HI',16,16)
    add('MN',14,14)
    add('BDP',15,4)
    add('R',15,7)
    add('EFKL',15,8)
    add('U',13,13)
    add('J',6,14)
    add('OQ',2,2)
    add('CG',2,6)
    add('S',5,5)
    add('AVWXYT',7,7)
    add('Z',9,9)
    add('03689',5,5)
    add('12457',9,9)
    add('.,:;…',9,9)
    add('-–—_+=$€£#@%',7,7)
    add('&',7,7)
    add('•·',6,6)
    return table
TABLE=build()
# Total spacing tapers independently of the optical stroke change.
KNOTS=((10,1.5),(11,1.5),(12,1),(14,1),(16,.5),(18,.5),(20,0))
def extra(c,edition):
    if c=='space':return (0,20)
    if c=='.notdef':return (7,7)
    if c[0]=='I':
        beam=(c=='I')==(edition=='Bridge')
        return (10,10) if beam else (16,16)
    return TABLE.get(c[0],(8,8))

# Fraction of the display cut given back at text sizes. At 13px a
# full round loses 1.5/1000 em per side on O and 1/1000 em on o.
RETURN={10:1,11:1,12:.75,14:.75,16:.5,18:.25,20:0}
