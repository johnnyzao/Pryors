# Crossed hinged frames with a tensioned canvas hammock.
for s in (-1,1):
    y=.32*s
    beam((-.81,y,.015),(.751,y,.953),.041,.051,2,True,not lod)
    beam((-.821,s*.273,.356),(.766,s*.273,.028),.044,.056,2,True,not lod)
    beam((.624,s*.227,.06),(.276,s*.227,.654),.036,.047,2,True,not lod)
    if not lod:
        for x,z in [(-.405,.267),(.29,.674)]:
            pipe([(x,.22*s,z),(x,.35*s,z)],.015,5,5)
        for t in range(2):
            x=.376+t*.083
            box((x,.26*s,.121-(x-.376)*.18),(.032,.024,.044),2)
for x,z in [(-.806,.36),(.737,.938),(.684,.048)]:
    pipe([(x,-.319,z),(x,.319,z)],.032,2,[5,4,3][lod],not lod)
profile=[(-.803,.39),(-.715,.35),(-.569,.29),(-.389,.268),(-.173,.29),(.014,.352),(.217,.466),(.385,.594),(.571,.771),(.755,.96)]
for j in range(len(profile)-1):
    a,z=profile[j]
    b,h=profile[j+1]
    if not lod:railhit((a,0,z),(b,0,h),.508,.022)
index=[list(range(10)),[0,2,3,5,7,9],[0,3,6,9]][lod]
count=[3,2,1][lod]
for j in range(count):
    def strip(i,t):
        x,z=profile[i]
        return (x,.51*(t-.5),z-.041*sin(t*pi)*sin(i*pi/9))
    q=[strip(i,j/count) for i in index]
    r=[strip(i,(j+1)/count) for i in index]
    for h in range(len(index)-1):
        quad=[q[h],q[h+1],r[h+1],r[h]]
        uv=[(20+345*index[l]/9,904+112*t/count) for l,t in [(h,j),(h+1,j),(h+1,j+1),(h,j+1)]]
        face(quad,7,uv)
        face(quad[::-1],7,uv[::-1])
