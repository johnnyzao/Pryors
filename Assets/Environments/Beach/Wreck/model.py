# Broken side courses and ribs with a through opening aft of centre.
def rib(x,s,h):
    r=x/4.5
    fall=max(r,0)**3
    return V((x-.65*fall*(1-h),s*(1.46-.61*r*r-.76*fall)*(.57+.43*sqrt(h)),.08+.22*r*r+.36*fall+1.73*h))
n=[14,10,7][lod]
bands=[7,4,2][lod]
for s in (1,-1):
    for j in range(bands):
        t=j/bands
        start=-4.5+.24*(j%3)
        stop=4.5-.05*(j%2)
        runs=[(start,-2.36-.10*(j%3)),(-.79+.15*(j%3),stop)] if s==1 else [(start,-3.18-.32*t),(.62+3.26*t,stop)]
        if s<0 and t>.62:runs=runs[1:]
        for a,b in runs:
            count=max(1,round(n*(b-a)/9))
            for i in range(count+1):
                x=a+(b-a)*i/count
                q=rib(x,s,t+.001)
                r=rib(x,s,t+.997/bands)
                if i==0 and a>-2:q.x+=.12
                if i==count and b<0:r.x-=.09
                step=Y*(s*.081)
                ring=[q,q+step,r+step,r]
                if s<0:ring.reverse()
                if i:
                    join(prev,ring,0 if j%3!=1 else 2)
                    railhit(old,(q+r+step)/2,.115,(r-q).length+.01)
                if i==0:face(ring[::-1],3)
                if i==count:face(ring,3)
                prev=ring
                old=(q+r+step)/2
    for j,x in enumerate([-4.23,-3.54,-2.84,-.38,.42,1.16,1.96,2.77,3.55,4.14]):
        h=([1.06,.87,.96,1.03,1,.95,1.02,1.04,.94,1.04] if s>0 else [.91,.52,.33,.41,.19,.68,.44,.53,.73,.81])[j]
        if lod==2 and j%2:continue
        pos=lambda f:rib(x,s,f)-Y*(s*.045)
        if lod==0:
            beam(pos(0),pos(h*.27),.137,.128,2,True)
            beam(pos(h*.27),pos(h),.117,.115,3,True)
        else:beam(pos(0),pos(h),.125,.126,2)
        if not lod and j%3==0:
            beam(pos(h-.05),pos(h)+V((.042,.016,.11)),.045,.065,3)
for j in range([7,4,2][lod]):
    a=-4.38+8.76*j/[7,4,2][lod]
    b=-4.38+8.76*(j+1)/[7,4,2][lod]
    beam(rib(a,0,0),rib(b,0,0),.19+.002*j,.14,0,True)
if not lod:
    for j in range(10):
        x=-4.2+j*.84
        if -2.35<x<-.7:continue
        beam(rib(x,-1,0),rib(x,1,0),.134,.115,2)
    for j in range(4):
        beam((-.48,.26*j-.43,.22),(2.75-.38*j,.23*j-.51,.31),.186,.055,2)
beam(rib(4.5,0,0),rib(4.5,0,1.02),.18,.18,2,True)
