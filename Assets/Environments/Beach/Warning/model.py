"""Signs.png, left plate. The folded edge and unseen back use oxidised iron."""
from mathutils.geometry import tessellate_polygon

pipe([(0,0,0),(0,0,2)],.062,3,[8,6,4][lod])
collision((0,0,1),(.112,.112,2))

# Front drawing in the source image frame. Keep the stencil continuous across triangles.
def point(x,y,depth):
    return ((x-350)*.72/420,depth,1.9-(y-69)*.0017)

def paint(path,depth,k):
    pts=[V(point(x,y,depth)) for x,y in path]
    for tri in tessellate_polygon([pts]):
        q=[pts[i] if isinstance(i,int) else i for i in tri]
        area=(q[1]-q[0]).cross(q[2]-q[0]).y
        # The tessellator can emit a zero-area face through three wave peaks.
        if abs(area)<1e-6:
            continue
        if area<0:
            q.reverse()
        face(q,k,[(820+p.x*480,128*k+10+(1.9-p.z)*157) for p in q])

outline=[(329,81),(350,69),(372,81),(560,420),(555,444),(533,456),
         (166,456),(144,444),(140,420)]
if lod==1:
    outline=[(333,69),(367,69),(560,426),(541,456),(159,456),(140,426)]
elif lod==2:
    outline=[(350,69),(560,456),(140,456)]
back=[point(x,y,.059) for x,y in outline]
join(back,[point(x,y,.085) for x,y in outline],10)
cap(back[::-1],5)
paint(outline,.085,1)
paint([(351,121),(513,415),(188,415)],.086,4)
for i,w in enumerate((.62,.45,.28,.11)):
    collision((0,.072,1.322+i*.163),(w,.026,.163))

# Breaking lip above the trough and a separate row of ripples.
crest=[(224,374),(256,319),(293,272),(323,252),(354,245),(382,249),
       (402,262),(416,283),(390,274),(369,278),(353,297),(357,323),
       (373,345),(398,359),(432,364),(468,355),(474,367),(429,378),
       (382,366),(340,379),(290,367),(249,379)]
if lod==1:
    crest=crest[::2]+[crest[-1]]
elif lod==2:
    crest=[(224,374),(295,269),(357,241),(415,282),(351,281),(372,354),
           (470,369),(340,379),(290,367)]
paint(crest,.087,0)
if lod<2:
    ripple=[(218,382),(243,390),(265,384),(289,378),(314,384),(339,390),
            (360,384),(382,378),(405,383),(429,390),(453,384),(480,378)]
    if lod:
        ripple=[ripple[i] for i in (0,1,3,5,7,9,11)]
    paint(ripple+[(x,y+14) for x,y in ripple[::-1]],.087,0)
if not lod:
    for x,y in [(351,104),(181,429),(521,429)]:
        paint([(x+11*cos(i*pi/3),y+11*sin(i*pi/3)) for i in range(6)],.087,5)
