"""Shared inventory, feature tags and shared and family-specific capital forms."""
import crossings,steel,rivers,iron
layers=(crossings,steel,rivers,iron)
modules={spec[0]:mod for mod in layers for spec in mod.alternates}
holes=set().union(*(mod.holes for mod in layers))
extra_cuts={key:value for mod in layers for key,value in mod.extra_cuts.items()}
new=[alt for mod in layers for alt in mod.alternates]
editions={'Default':'Tynecut Grotesk','Bridge':'Tynecut Bridge'}
core={'H':'H.camber','A':'A.span','K':'K.strut','I':'I.beam','X':'X.truss'}
shared={c:core[c] for c in 'HA'}
bridge_only={c:core[c] for c in 'KIX'}
def selected(edition):
    return core if edition=='Bridge' else shared
tags={'H.camber':7,'I.beam':14,'K.strut':15,'X.truss':16,'A.span':19}
inventory={key:(postname,label) for key,postname,label,width,ends in new}
assert set(inventory)==set(tags)==set(core.values())
def features(name,edition):
    parts=[]
    for key,i in tags.items():
        ps,title=inventory[key]
        if key in selected(edition).values():title=('Straight ' if key[0] in shared else 'Standard ')+key[0]
        tag=f'ss{i:02}'
        parts.append(f'feature {tag} {{featureNames {{name "{title}";}}; sub {name(key[0])} by {ps};}} {tag}; ')
    return ''.join(parts)
def balance(c,w,pad,right):
    return pad,right
