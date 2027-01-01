# Boarded fish store. Front faces -Y.
for x in (-1.84,0,1.84):
    for y in (-1.32,1.32):
        box((x,y,.163),(.175,.175,.326),2,True)
box((0,0,.29),(3.86,2.77,.16),2)
collision((0,0,1.49),(3.84,2.73,2.4))
def roof(y):return 2.71-.15*y
for s in [-1,1]:
    y=s*1.319
    n=[22,10,4][lod]
    for j in range(n):
        w=3.82/n
        x=-1.91+(j+.5)*w
        z=roof(y)
        beam((x,y,.357),(x,y,z),( .07+.008*(j%3)),w-.003,3 if j%5 else 4,ends=False)
    if not lod:box((0,y*.971,1.46),(3.8,.025,2.22),0)
    n=[15,7,3][lod]
    for j in range(n):
        w=2.57/n
        y=-1.285+(j+.5)*w
        beam((s*1.875,y,.348),(s*1.875,y,roof(y)),w-.003,.074+.008*(j%3),3 if j%4 else 4,ends=False)
    for y in (-1.347,1.347):
        box((s*1.91,y,(roof(y)+.34)/2),(.094,.109,roof(y)-.34),2)
# Inset closed door, battens, braces, hinges and keeper.
box((-.28,-1.384,1.474),(1.17,.064,2.26),0)
for i in range([7,3,1][lod]):
    w=1.09/[7,3,1][lod]
    x=-.825+(i+.5)*w
    beam((x,-1.43,.39),(x,-1.43,2.54),.05,w-.004,3)
for z in (.65,2.278):
    box((-.28,-1.476,z),(1.061,.05,.12),3)
    if lod<2:
        box((-.68,-1.512,z),(.459,.025,.062),10)
        pipe([(-.9,-1.53,z-.068),(-.9,-1.53,z+.068)],.024,5,6)
        if not lod:
            for x in (-.79,-.56):pipe([(x,-1.523,z),(x,-1.545,z)],.013,5,5)
beam((-.789,-1.479,.72),(.223,-1.479,2.2),.049,.128,3)
box((.225,-1.509,1.37),(.29,.084,.064),5)
if not lod:box((.267,-1.54,1.33),(.055,.058,.15),10)
# Lean-to roof and scabbed rust patches.
def sheet(x,w,y0,y1,offset,k):
    beam((x,y0,roof(y0)+offset),(x,y1,roof(y1)+offset),w,.052,k)
for i in range([10,5,1][lod]):
    w=4/[10,5,1][lod]
    sheet(-2+w*(i+.5),w,-1.58,1.5,.034+(i%2)*.008,9)
if lod<2:
    sheet(.685,.72,-1.59,-.41,.108,10)
    sheet(1.499,.601,-1.28,-.38,.116,4)
    for x in (-1.69,-.55,.76,1.72):sheet(x,.121,-1.55,1.48,-.043,2)
if not lod:
    for j in range(17):
        x=-1.956+j*.238
        sheet(x,.029,-1.572,1.496,.07,9)
collision((0,0,2.74),(4,3.06,.107),0,0,8.53)
