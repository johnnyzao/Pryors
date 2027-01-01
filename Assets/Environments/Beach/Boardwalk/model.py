# Cross-laid weathered slats, short posts, rope under its own weight.
end=ID.endswith('End')
def deck(x):return .167-(.139*(x+2)/4 if end else 0)
beam((-2,0,deck(-2)-.041),(2,0,deck(2)-.041),1.53,.088,2,True)
n=[17,11,5][lod]
for j in range(n):
    x=-2+4*j/n+.004
    y=x+4/n-.008
    k=3 if j%5 else 2
    a,b,c,e=(x,-.787,deck(x)+.006),(y,-.787,deck(y)+.006),(y,.787,deck(y)+.006),(x,.787,deck(x)+.006)
    face([a,b,c,e],k)
    if not lod:
        face([e,c,V(c)-Z*.034,V(e)-Z*.034],k)
        face([a,V(a)-Z*.034,V(b)-Z*.034,b],k)
if not lod:
    for s in (-1,1):
        beam((-1.995,.715*s,.072),(1.989,.715*s,deck(2)-.095),.084,.144,2)
for s in (-1,1):
    xs=[-1.93,-.64,.64,1.93][:3 if end else 4]
    for j,x in enumerate(xs):
        beam((x,s*.766,deck(x)-.162),(x,s*.766,deck(x)+.413),.11,.106,3,True,ends=lod==0)
        if j==0:continue
        m=[3,2,1][lod]
        line=[]
        for t in range(m+1):
            u=t/m
            xx=(xs[j-1]+.037)*(1-u)+(x-.037)*u
            line.append((xx,s*.766,deck(xx)+.345-.123*4*u*(1-u)))
        if lod<2:pipe(line,.018,6,3,False)
        else:
            a,b=map(V,line)
            for sign in (-1,1):face([a,b,b+Z*.038,a+Z*.038][::sign],6)
