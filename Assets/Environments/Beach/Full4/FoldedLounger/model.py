# Nested rails and rolled cloth in the closed position.
for s in (-1,1):
    beam((-.75,.31*s,.041),(.75,.31*s,.062),.051,.08,2,True,not lod)
    beam((-.654,.26*s,.079),(.693,.26*s,.116),.041,.062,2,True,not lod)
    if not lod:
        pipe([(.12,s*.251,.068),(.12,s*.347,.068)],.016,5,5)
for x,z in [(-.71,.053),(-.579,.102),(.63,.119)]:
    pipe([(x,-.291,z),(x,.291,z)],.037,2,[6,4,3][lod],not lod)
p=[(-.615,.096),(-.56,.141),(-.313,.113),(.219,.121),(.625,.156),(.665,.127)]
indices=[range(6),[0,1,2,4,5],[0,2,5]][lod]
q=[(p[i][0],-.239,p[i][1]) for i in indices]
r=[(x,.239,z) for x,y,z in q]
join(q,r,7,False)
join(r,q,7,False)
if not lod:
    for s in (-1,1):
        beam((-.56,.237*s,.141),(-.313,.237*s,.113),.012,.01,7,ends=False)
        beam((-.313,.237*s,.113),(.219,.237*s,.121),.011,.011,7,ends=False)
collision((0,0,.079),(1.32,.497,.104))
