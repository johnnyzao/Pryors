"""Drawing coordinates to the local visual mesh, in project units."""
X=lambda x:(x-994)/25
Z=lambda y:(480-y)/25
D=lambda d:d/25

def indices(n,steps):
    return [list(range(0,n+1,s)) for s in steps]

def plate(k,name,path,depth,bevel,centre=0,**kw):
    k.plate(name,[(X(x),Z(y)) for x,y in path],D(centre-depth),D(centre+depth),c=D(bevel),**kw)
