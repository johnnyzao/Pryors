"""Single U scaffold. Local X runs from the open end to the rear, centimetres."""
import json
import sys
from pathlib import Path
from mathutils import Vector

here = Path(__file__).resolve().parent
sys.path.append(str(here.parents[1] / 'Shared/SteelProps'))
from steel import Steel

boxes = []
spec = dict(id='FightStand', family='BettingTable', sheet='../Tables', content='Pipas/Tables',
            atlas=2048, size_cm=[1780, 1010, 340], budget=6500, moves={}, mount='floor',
            meshes={'': dict(collision=boxes)})
(here/'prop.json').write_text(json.dumps(spec))
kit = Steel(__file__)


def build(lod):
    m = kit.mesh()

    def solid(x, y, z, w, d, h):
        if not lod:
            boxes.append(dict(centre_cm=[x, y, z], size_cm=[w, d, h]))

    def block(x, y, z, w, d, h, skin='band'):
        kit.bx(m, (x-w/2, y-d/2, z-h/2), (x+w/2, y+d/2, z+h/2),
               {'fklr': skin, 'tb': 'deck' if skin == 'band' else skin})

    def beam(a, b, r):
        a, b = Vector(a), Vector(b)
        u = (b-a).normalized()
        v = u.cross(Vector((0, 0, 1))).normalized()
        w = u.cross(v)
        for n, t in [(v,w), (-v,w), (w,v), (-w,v)]:
            kit.face(m, [p+r*(n+t*s) for p,s in [(a,-1),(a,1),(b,1),(b,-1)]],
                     tuple(n), 'post', [(0,0),(0,1),(1,1),(1,0)])

    def floor(x, y, w, d, cuts):
        solid(x,y,230,w,d,20)
        nx, ny = cuts if lod == 0 else (1,1)
        for i in range(nx):
            for j in range(ny):
                block(x+((i+.5)/nx-.5)*w,y+((j+.5)/ny-.5)*d,236,w/nx-.12,d/ny-.12,8)
        block(x,y,225,w-2.6,d-2.6,14)

    def rail(x,y,dx,dy,count):
        solid(x+dx/2,y+dy/2,290,abs(dx)+6,abs(dy)+6,100)
        for z in ([286,337] if lod<2 else [337]):
            kit.tube(m, (y if dx else x,z), 0 if dx else 1, 3,
                     x if dx else y,(x+dx) if dx else (y+dy), (8,5,4)[lod],'bar')
        for i in range(count+1):
            if lod==2 and i%2 and i<count: continue
            a,b = x+dx*i/count,y+dy*i/count
            kit.tube(m,(a,b),2,3.8,219,337,(8,5,4)[lod],'post','plain')
            if not lod:
                kit.tube(m,(a,b),2,5,279,293,8,'bar','plain','plain')

    def leg(x,y):
        block(x,y,110 if lod else 111,10,10,220 if lod else 218,('post',(0,0,1,1),True))
        if not lod: block(x,y,2,20,20,4,'foot')
        solid(x,y,110,12,12,220)

    floor(595,0,210,980,(2,4))
    # Sagging safety chains across the back bays below the handrail.
    if lod<2:
        for i in range(8):
            for j in range(4):
                def link(k):
                    return (694,-683+170.75*(i+k/4),282-16*(1-(k/2-1)**2))
                beam(link(j),link(j+1),1.1+.2*(j%2))
    rail(494,-482,0,964,6)
    rail(694,-683,0,1366,8)
    for x in (501,688):
        for y in (-235,0,235): leg(x,y)
        if lod<2:
            for s in (-1,1): beam((x,s*3,14),(x,235*s,218),3)
    for s in (-1,1):
        floor(195,595*s,1010,210,(4,2))
        floor(140,795*s,180,190,(1,1))
        rail(-304,s*494,790,0,5)
        rail(-304,s*694,351,0,2)
        rail(235,s*694,451,0,3)
        rail(-305,506*s if s>0 else -682,0,176,1)
        rail(54,884*s,172,0,1)
        rail(225,701 if s>0 else -871,0,170,1)
        for y in (502*s,688*s):
            for x in (-298,-100,100,300,501,688): leg(x,y)
            if lod<2:
                for x in (-298,100,300,501):
                    beam((x,y,12),(x+190,y,218),3)
        for x in (61,219): leg(x,878*s)
        for i in range(15):
            x,z = -298+i*24,(i+1)*16
            solid(x,795*s,z/2,24,188,z)
            block(x,795*s,z-3,23.9,188.4,6)
            if not lod: block(x-10,795*s,z-11,4,184,9.8,'post')
        for y in (705*s,885*s):
            beam((-310,y,7),(50,y,230),5)
            beam((-310,y,96),(50,y,336),3)
            for i in range(4):
                x,z=-306+i*118,10+i*78
                block(x,y,z+43,6,7,90,'bar')
            # Six spans follow the sloping rail from its first post to its last.
            # The fourth post is the end of the rail, never the start of another span.
            for span in range(6):
                solid(-279+60*span,y,68+40*span,60,7,136)
        # Shelves cantilevered over the lower rail.
        block(0,449*s,337,184,126,6)
        for x in (-75,75):
            block(x,494*s,282,7,7,106,'post')
            beam((x,494*s,266),(x,395*s,334),3)
    block(449,0,337,126,184,6)
    for y in (-75,75):
        block(494,y,282,7,7,106,'post')
        beam((494,y,266),(395,y,334),3)
    return {'Frame': (m,(0,0,0))}


kit.finish(build)
spec['size_cm'] = [json.loads((here/'report.json').read_text())['LOD0']['size_cm'][i] for i in (1,0,2)]
(here/'prop.json').write_text(json.dumps(spec, indent=2))
