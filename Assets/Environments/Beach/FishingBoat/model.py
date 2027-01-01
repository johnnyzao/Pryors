# Aft transom and rising stem. Inner and outer carvel planking meet at the rail.
def station(u,h,side,inset=0):
    w=.95*(1-.35*(2*u-1)**2-.60*u**5)
    z=.05+.06*(2*u-1)**2+.29*u**7
    return V((-3+6*u-.36*(1-h)*u**5,side*(w*(.54+.46*sqrt(h))-inset),z+h*(.78+.12*(2*u-1)**2)))
n=[14,9,7][lod]
levels=[[0,.12,.32,.52,.71,.89,1],[0,.25,.6,.88,1],[0,.36,.88,1]][lod]
for i in range(n+1):
    u=i/n
    outer=[station(u,h,1) for h in levels]
    inner=[station(u,h,1,min(.047,.021+.12*(1-u))) for h in levels]
    inner[0].z+=.072
    mirror=lambda seq:[V((a,-b,c)) for a,b,c in seq[::-1]]
    ring=mirror(outer)+outer+inner[::-1]+mirror(inner[::-1])
    colors=[0]*(len(levels)-2)+[1]
    if i:
        join(prev,ring,colors[::-1]+[0]+colors+[3]+[0 if j%2 else 2 for j in range(len(levels)-1)]+[2]+[0 if j%2 else 2 for j in range(len(levels)-1)]+[3])
        mid=(i-.5)/n
        for sign in (-1,1):
            railhit(station((i-1)/n,.59,sign,.026),station(u,.59,sign,.026),.125,.82)
        railhit(station((i-1)/n,0,0),station(u,0,0),abs(station(mid,.09,1).y)*2,.135)
    prev=ring
    if i in (0,n):
        for j in range(1,len(levels)*2):
            q=[ring[j-1],ring[j],ring[-j-1],ring[-j]]
            face(q if i else q[::-1],2)
if not lod:
    for side in (-1,1):
        for j in range(1,14,2):
            u=j/14
            for top,bottom in ((.985,.26),(.26,.025)):
                beam(station(u,top,side,.058),station(u,bottom,side,.058),.054 if top>.5 else .049,.052,3)
        pipe([station(i/n,1,side,.018) for i in range(n+1)],.036,3,5)
for u in (.19,.45,.72):
    beam(station(u,.68,-1,.026),station(u,.68,1,.026),.265,.058,3,True)
for u in (0,1):
    beam(station(u,0,0)-Z*.026,station(u,1,0)+Z*.052,.115,.084,2,True)
# Slightly raked transom boards
for j in range([5,2,1][lod]):
    count=[5,2,1][lod]
    h0,h1=j/count,(j+1)/count
    a,b=station(0,h0,1),station(0,h1,1)
    box((-2.972,0,(a.z+b.z)/2),(.065,2*b.y-.025,b.z-a.z-.001),3,True)
if lod<2:
    for j in range(5):
        beam(station(j/5,0,0),station((j+1)/5,0,0),.09-j*.001,.09,0)


