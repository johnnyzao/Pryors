"""Right-hand beach sign. The hidden back is plain salt-weathered timber."""
from mathutils.geometry import tessellate_polygon

# Offset the post towards the tail, directly behind the pair of rusted pins.
post=-.0775
pipe([(post,0,0),(post,0,2)],.06,3,[8,5,4][lod])
collision((post,0,1),(.11,.11,2))

def point(x,y,depth):
    return ((x-955)*.84/542,depth,1.82-(y-174)*.00155)

def paint(path,depth,k):
    pts=[V(point(x,y,depth)) for x,y in path]
    for tri in tessellate_polygon([pts]):
        q=[pts[i] if isinstance(i,int) else i for i in tri]
        if (q[1]-q[0]).cross(q[2]-q[0]).y<0:
            q.reverse()
        face(q,k,[(735+p.x*480,128*k+9+(1.82-p.z)*270) for p in q])

outline=[(684,205),(703,183),(1091,174),(1226,290),(1223,302),
         (1091,426),(701,430),(684,411)]
if lod:
    outline=[(684,183),(1091,174),(1226,294),(1091,426),(684,430)]
back=[point(x,y,.056) for x,y in outline]
join(back,[point(x,y,.098) for x,y in outline],2)
cap(back[::-1],3)
paint(outline,.098,3)
collision((-.104,.077,1.62),(.632,.042,.38))
collision((.264,.077,1.626),(.11,.042,.26))
collision((.356,.077,1.63),(.074,.042,.104))

n=[8,6,4][lod]
head=[(984+29*cos(i*2*pi/n),267+29*sin(i*2*pi/n)) for i in range(n)]
paint(head,.1,0)
stroke=[(806,301),(882,256),(895,256),(946,288),(992,325),(961,336),
        (914,323),(851,339),(905,301),(883,284),(817,318),(806,314)]
if lod==1:
    stroke=[stroke[i] for i in (0,1,4,6,7,8,9,10)]
elif lod==2:
    stroke=[(803,312),(886,250),(993,329),(850,336),(904,302),(884,285)]
paint(stroke,.1,0)
if lod<2:
    wave=[(751,353),(776,343),(800,339),(825,345),(856,355),(884,349),
          (910,340),(933,343),(959,352),(986,346),(1013,336),(1071,352)]
    if lod:
        wave=[wave[i] for i in (0,2,4,6,8,10,11)]
    paint(wave+[(x,y+19) for x,y in wave[::-1]],.1,0)
if not lod:
    for y in (203,401):
        paint([(905+11*cos(i*2*pi/5),y+11*sin(i*2*pi/5)) for i in range(5)],.1,10)
