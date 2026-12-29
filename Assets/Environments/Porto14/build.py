"""Porto 14. Blender 4.5, UE centimetres. The chapel faces -X."""
from pathlib import Path
import math, sys, json, bpy
from math import sin,cos,pi
D=Path(__file__).resolve().parent
R=D.parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(D.parent/'CornerMarket/Architecture'))
import workshop as w
from workshop import block as B, bar, extrude, sloped
G,A,T,I,W,C='granite','plaster','roof','iron','wood','Cobalt'
src=D.parent/'Pharmacy/surfaces/maps'
mats={}
for k,s in [(G,80),(A,300),(T,200),(I,100),(W,120),(C,960)]:
    tint={W:(.17,.16,.15),G:(.58,.55,.49),C:(.79,.86,1.)}.get(k,(1,1,1))
    w.material(k,[(D if k==C else src)/(k+'_'+tag+'.png') for tag in ('basecolor','normal','orm')],s,tint)
    mats[k]='/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_'+k
    if k in (W,G,C):
        prefix='' if k==C else '../Pharmacy/surfaces/maps/'
        mats[k]=dict(color=tint,**{tag:prefix+k+'_'+suffix+'.png' for tag,suffix in zip(('base','normal','orm'),('basecolor','normal','orm'))})
name='SM_Chapel'
boxes=[]
def solid(x,X,y,Y,z,Z):
    if lod==0:boxes.append([(x+X)/2,(y+Y)/2,(z+Z)/2,X-x,Y-y,Z-z])
def face(front,pos):
    global block,point
    def point(a,d,z):return (pos-d,a,z) if front else (a,pos+d,z)
    def block(k,a,b,d,e,z,Z):
        x,y,_=point(a,d,z)
        X,Y,_=point(b,e,Z)
        B(k,x,X,y,Y,z,Z)
def arch(a,z,r,h,d,t,thick=15,angle=0):
    count=(14,9,6)[lod]
    def pt(i,b,o):
        q=angle+(pi-2*angle)*i/count
        return point(a+(r+b)*cos(q),o,z+(h+b)*sin(q))
    for i in range(count):
        def end(i):return [pt(i,0,d),pt(i,thick,d),pt(i,thick,d+t),pt(i,0,d+t)]
        extrude(end(i),end(i+1),G)
def door(a,b,z,Z,main=False):
    r=(b-a)/2
    m=a+r
    block(W,a,b,2,7,z,Z)
    for x in (a,b):block(G,x-11,x+11,1,24,z,Z+13)
    block(G,a-17,b+17,1,28,Z,Z+21)
    block(G,a-29,b+29,0,34,Z+21,Z+30)
    block(G,a-32,b+32,-3,55,-5,15)
    solid(-1305,-1249,a-32,b+32,-5,15)
    if main:
        for i in (0,1):arch(m,Z+30,r+14+i*11,79+i*9,8,24,10,.35)
        block(G,m-18,m+18,0,31,Z+91,Z+125)
    if lod==2:return
    block(I,m-2,m+2,7,10,z,Z)
    for x,X in [(a+14,m-5),(m+5,b-14)]:
        for i in range(4):
            q=z+(Z-z)*i/4+5
            top=q+(Z-z)/4-10
            block(I,x,X,7,9,q,top)
            block(W,x+3,X-3,9,12,q+3,top-3)
            if not lod:
                block(W,x+10,X-10,12,14,q+11,top-11)
        if not lod:
            h=m+(-13 if x<m else 13)
            for q in (109,139):bar(I,point(h,12,q),point(h,19,q),2)
            bar(I,point(h,19,109),point(h,19,139),2)
def window(a,z,r,h,ped=False):
    block(I,a-r,a+r,2,6,z,z+h)
    for t in (a-r,a+r):block(G,t-8,t+8,1,18,z-8,z+h+7)
    for t in (z,z+h):block(G,a-r-14,a+r+14,0,24,t-9,t+8)
    if ped:arch(a,z+h+8,r+13,45,2,22,12)
    if lod<2:
        for x in range(-1,2):block(W,a+x*r/2-2,a+x*r/2+2,6,9,z,z+h)
        for t in range(1,6):block(W,a-r,a+r,6,9,z+h*t/6-2,z+h*t/6+2)
def finial(x,y,z,s=1):
    B(G,x-21*s,x+21*s,y-21*s,y+21*s,z,z+36*s)
    for (a,r),(b,t) in zip([(36,13),(51,9),(72,20),(90,13),(97,6)],[(51,9),(72,20),(90,13),(97,6),(117,1)]):
        def ring(h,r):return [(x+r*s*cos(i*pi/4),y+r*s*sin(i*pi/4),z+h*s) for i in range(8)]
        if lod==2:
            bar(G,(x,y,z+36*s),(x,y,z+105*s),12*s,5)
            break
        extrude(ring(a,r),ring(b,t),G)
def cross(x,y,z,s):
    B(G,x-7*s,x+7*s,y-7*s,y+7*s,z,z+150*s)
    B(G,x-7*s,x+7*s,y-48*s,y+48*s,z+94*s,z+108*s)
def build():
    B(A,-1249,1249,-600,599,-63,930)
    B(A,-1249,419,-600,599,930,1100)
    solid(-1260,1259,-610,610,-65,930)
    solid(-1250,420,-600,600,930,1100)
    for x,X,h in [(-1250,420,1100),(420,1250,930)]:
        B(G,x-1,X+1,-610,611,-65,115)
        B(G,x,X,-615,615,109,122)
        B(C,x,X,599,602,121,h)
        B(G,x-13,X+13,-617,617,h-27,h)
        B(G,x-22,X+22,-623,623,h,h+16)
        if lod<2:B(G,x-18,X+18,-619,619,h-45,h-36)
        for y in (-620,620):sloped(T,x,X,y,140,h+24,h+239,18)
        bar(T,(x,140,h+238),(X,140,h+238),12,8)
        def cap(k):return [(k,-615,h+14),(k,140,h+230),(k,615,h+14)]
        extrude(cap(x),cap(X),A)
        if not lod:extrude(cap(x),cap(X),None,'roof')
        for side in (-1,1):
            for xx in (x+24,X-24):
                yy=side*579
                B(G,xx-25,xx+25,yy-37,yy+37,0,h)
                B(G,xx-31,xx+31,yy-43,yy+43,0,146)
                B(G,xx-35,xx+35,yy-46,yy+46,h-65,h-28)
    face(True,-1250)
    block(C,-594,594,-2,3,118,1073)
    for a,b in [(-600,-512),(-335,37),(274,600)]:block(G,a,b,0,12,-65,121)
    block(G,-225,-173,0,20,0,1085)
    door(-511,-336,15,342)
    door(37,274,15,451,True)
    window(-420,643,55,72)
    window(155,654,78,278,True)
    face(False,600)
    for a in (-610,179,819):window(a,661 if a<420 else 545,68,263)
    window(1055,277,49,139)
    for a in (-1210,402,1223):
        if not lod:
            bar(I,(a,624,28),(a,624,1070 if a<420 else 922),6)
            for z in range(45,919,223):block(I,a-9,a+9,13,31,z,z+6)
    for x,h in [(-1250,1100),(420,1100)]:
        def ped(k):return [(k,-224,h+15),(k,165,h+274),(k,614,h+15)]
        extrude(ped(x-13),ped(x+17),C)
        for y in (-224,614):
            for off,r in [(0,18),(22,9)]:
                bar(G,(x-15,y,h+16+off),(x-15,165,h+278+off),r,6)
            finial(x,y,h+40)
        cross(x,165,h+277,1)
        if not lod:
            for r,d in [(79,9),(64,11),(39,10)]:
                for i in range(20):
                    def q(t):return (x-32,165+r*cos(t*pi/10),h+138+r*1.14*sin(t*pi/10))
                    bar(G,q(i),q(i+1),d,6)
            cross(x-34,165,h+91,.62)
    # Bell chamber, set back above the narrow secondary entrance.
    x,y=-954,-392
    B(C,x-195,x+195,y-195,y+195,1112,1630)
    solid(x-196,x+196,y-196,y+196,1110,1740)
    for sx in (-1,1):
        for sy in (-1,1):
            a,b=x+sx*174,y+sy*174
            B(G,a-26,a+26,b-26,b+26,1113,1640)
            finial(a,b,1732,.92)
    for front,pos,a in [(True,x-195,y),(False,y+195,x)]:
        face(front,pos)
        block(I,a-77,a+77,1,4,1260,1473)
        for i in range(10):
            def ray(t):return point(a+77*cos(t*pi/10),4,1473+90*sin(t*pi/10))
            extrude([point(a,4,1473),ray(i),ray(i+1)],[point(a,1,1473),tuple(ray(i)[k]+(3 if front and k==0 else -3 if not front and k==1 else 0) for k in range(3)),tuple(ray(i+1)[k]+(3 if front and k==0 else -3 if not front and k==1 else 0) for k in range(3))],I)
        arch(a,1473,77,90,0,23,20)
        for u in (-87,87):block(G,a+u-10,a+u+10,1,23,1251,1474)
        block(G,a-110,a+110,0,28,1240,1260)
        block(W,a-59,a+59,5,21,1485,1502)
        block(G,a-7,a+7,5,16,1300,1490)
        for z,r,t in [(1317,61,44),(1334,44,31),(1394,31,25),(1420,25,11)]:
            def ring(z,r):return [point(a+r*cos(i*pi/6),17+14*sin(i*pi/6),z) for i in range(12)]
            extrude(ring(z,r),ring({1317:1334,1334:1394,1394:1420,1420:1430}[z],t),G)
    for z,b,t in [(1610,208,29),(1639,224,15),(1718,212,16)]:
        B(G,x-b,x+b,y-b,y+b,z,z+t)
    for side in (-1,1):
        for i in range(-4,5,1 if lod<2 else 2):
            for a,b in [(x+side*191,y+i*38),(x+i*38,y+side*191)]:
                B(G,a-8,a+8,b-8,b+8,1654,1718)
                if not lod:B(G,a-12,a+12,b-12,b+12,1673,1690)
    for z,Z,b,t in [(1734,1770,186,151),(1770,1820,151,87),(1820,1910,87,38),(1910,1930,43,43)]:
        def ring(z,r):return [(x+r*i,y+r*j,z) for i,j in [(-1,-1),(-1,1),(1,1),(1,-1)]]
        extrude(ring(z,b),ring(Z,t),G)
    cross(x,y,1930,.8)
    solid(x-95,x+95,y-95,y+95,1740,1910)
tri=[]
for lod in range(3):
    w.parts.clear()
    build()
    obj=w.mesh(name if not lod else name+'_LOD'+str(lod),[p for group in w.parts.values() for p in group])
    # Centre each narrative band above the stone dado. Do not shift the tile joints between LODs.
    for p in obj.data.polygons:
        if obj.data.materials[p.material_index].name==C:
            for i in p.loop_indices:
                uv=obj.data.uv_layers[0].data[i].uv
                uv.y=(uv.y-.125)*1.02
                if abs(p.normal.x)>.9:
                    uv.x+=.599
                else:
                    uv.x=(uv.x+1250/960)*960/835
    w.select([obj])
    if not lod:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'Chapel.blend'),compress=True)
        roof=[w.mesh('UCX_'+name+'_%02d'%i,[v],False) for i,(_,v) in enumerate(w.solids)]
        w.select([obj,*roof])
    tri.append(len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(D/(obj.name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
(D/'manifest.json').write_text(json.dumps(dict(materials=mats,boxes=boxes,triangles=tri),indent=2))
print('CHAPEL',tri)
