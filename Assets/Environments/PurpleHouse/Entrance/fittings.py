"""House entrance parts in UE centimetres. Door origin is the hinge, key origin is its hook."""
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'Interior'), str(HERE.parents[1]/'TownBuildings')]
import interior as room
import houses

SHEET = HERE.parents[1]/'Shared/SteelProps'
room.SHEETS["SteelProps"] = SHEET
room.REGIONS["SteelProps"] = json.loads((SHEET/'regions.json').read_text())
room.COLOURS.update(plum="873DA3", plumrim="AC70BF", seal="1D1823")
PAINT="SteelProps:p_green"
BRASS="SteelProps:brass"
DARK="SteelProps:black"
EDGE="SteelProps:b_green"
STEEL="SteelProps:steel"
PLUM="Gloss:plum"

def plate(m, mat, x,z, rx,rz, front,back, n=12, hole=None):
    """Press a ring or disc along Y, with a genuine opening when it hangs from a pin."""
    def loop(cx,cz,a,b,y):
        return [(cx+a*math.cos(2*math.pi*i/n),y,cz+b*math.sin(2*math.pi*i/n)) for i in range(n)]
    a,b=loop(x,z,rx,rz,front),loop(x,z,rx,rz,back)
    if hole:
        u,v=loop(*hole,front),loop(*hole,back)
    else:
        m.poly(mat,*a)
        m.poly(mat,*reversed(b))
    for i in range(n):
        j=(i+1)%n
        m.poly(mat,a[i],b[i],b[j],a[j])
        if hole:
            m.poly(mat,a[i],a[j],u[j],u[i])
            m.poly(mat,b[j],b[i],v[i],v[j])
            m.poly(mat,u[i],u[j],v[j],v[i])

def door(m):
    # The panels are shallow enough to keep one authoritative collision slab.
    m.box(PAINT,-135.8,-2.5,.4,-.2,2.5,239.8,True)
    for sign in (-1,1):
        def trim(mat,x,z,w,h,near,far):
            lo,hi=sorted((sign*near,sign*far))
            m.box(mat,x,lo,z,x+w,hi,z+h,True)
        for x in (-135.8,-72.5,-10.2):
            trim(PAINT,x,.4,10,239.4,2.5,3.8)
        for z,h in ((.4,16),(87,12),(226,13.8)):
            trim(PAINT,-125.8,z,115.6,h,2.5,3.6)
        if m.level<2:
            for x in (-123,-60):
                for z,h in ((19,65),(102,121)):
                    trim(PAINT,x,z,47,h,2.5,3.1)
                    if m.level==0:
                        for xx in (x,x+44):
                            trim(EDGE,xx,z,3,h,3.1,3.7)
                        for zz in (z,z+h-3):
                            trim(EDGE,x+3,zz,41,3,3.1,3.7)
            trim(EDGE,-134,4,132,2,3.8,4)
        trim(PLUM,-132,94,8,24,3.8,4.7)
        trim(BRASS,-130,109,4,4,4.7,10)
        trim(BRASS,-131,109,19,3,10,13)
        if not m.level:
            plate(m,BRASS,-128,101,2.35,2.35,*sorted([sign*4.7,sign*5.2]))
            trim(DARK,-128.6,99.5,1.2,3,5.2,5.5)
            for z in (21,119,204):
                trim(BRASS,-2.4,z,2.4,14,3.8,5.5)

def mailbox(m):
    # Local origin is the wall contact at z=118. The top sheds rain clear of the slot.
    m.box("SteelProps:p_cream",-18,-9,-15,18,0,15,True,c=.6)
    m.box("SteelProps:p_navy",-19,-11,14,19,.1,16,True)
    m.box(DARK,-14,-9.6,6,14,-9,10,True)
    m.box(STEEL,-15,-11.2,9,15,-9,10.3,True)
    m.box(BRASS,-.23,-13,-2.25,.23,-9,-1.75,True)
    if m.level<2:
        m.box(DARK,-17,-9.3,-13.6,17,-9,-13,True)
        plate(m,BRASS,13,-8,1.5,1.5,-10,-9,10)
        m.box(DARK,12.7,-10.2,-9,13.3,-10,-7,True)
    if not m.level:
        for x in (-16,16):
            m.box("SteelProps:b_cream",x-.5,-9.3,-12,x+.5,-9,4,True)
        for x in (-10,10):
            m.box(STEEL,x-2,-10,-14,x+2,-9,-12,True)

def key(m):
    # Brass key with a round grip. Small chamfers disappear at the first LOD.
    n=(16,12,8)[m.level]
    plate(m,PLUM,0,-1.35,2.45,2.45,-.4,.4,n,(0,0,.52,.52))
    if m.level==0:
        plate(m,"Gloss:plumrim",0,-1.35,2.34,2.34,-.5,-.4,16,(0,-1.35,2.16,2.16))
    m.box(BRASS,-.74,-.23,-9.8,.74,.23,-3.8,True)
    if m.level<2:
        for i in range(4):
            z=-9.4+1.1*i
            m.box(BRASS,.73,-.22,z,1.08+i%2*.25,.22,z+.65,True)
        m.box(DARK,-.44,-.28,-9.6,-.19,-.22,-4.4,True)
    m.box(BRASS,-1.2,-.25,-4.8,1.2,.25,-3.75,True)

PARTS={"Door":door,"Letterbox":mailbox,"PurpleKey":key}

def build(name):
    result=[]
    for level in range(3):
        m=houses.Mesh(level)
        m.faces=room.Faces()
        PARTS[name](m)
        for k,v in m.faces.items():
            if k.startswith("SteelProps:"):
                m.faces.uv[k]=room.sheet_projection(m.faces,k)
            assert len(list(room.corners(m.faces,k)))*6==len(v)
            # Town vertices are rounded to millimetres. Reject collapsed faces after quantisation.
            for index in range(0,len(v),18):
                p,q,r=(v[index+i:index+i+3] for i in (0,6,12))
                u,w=([a-b for a,b in zip(o,p)] for o in (q,r))
                assert any(abs(u[i]*w[i-2]-w[i]*u[i-2])>1.e-6 for i in range(3)), (name,level,k,p,q,r)
        result.append(m.faces)
    return result

def solids(name):
    # The server moves a single box on the door hinge. Neither the hook nor the post box obstructs movement.
    return []

if __name__=="__main__":
    for name in PARTS:
        print(name,[sum(map(len,m.values()))//18 for m in build(name)])
