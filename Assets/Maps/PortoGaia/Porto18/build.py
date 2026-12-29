"""Beira-Rio market hall. Blender 4.5 source in centimetres, +Y south."""
from pathlib import Path
import math, json, sys, bpy
D = Path(__file__).resolve().parent
ROOT = D.parents[3]
CM = ROOT / 'Assets/Environments/CornerMarket/Architecture'
sys.dont_write_bytecode = True
sys.path.insert(0, str(CM))
import workshop as w
from workshop import block as B, bar, sloped, extrude, section

market = json.loads((CM/'manifest.json').read_text())
dest = '/Game/Pryors/Environments/Interiors/CornerMarket/'
mats = {}
for k in ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic'):
    n = 'Market'+k
    s = market['materials'][n]
    maps = [CM/s[t] for t in ('base','normal','orm')] if 'base' in s else None
    w.material(k,maps,market['projection_cm'][n],s['color'],s.get('emissive'),s.get('glass',False))
    mats[k] = s.get('unreal',dest+'M_CM_Architecture_'+n)
from math import sin,cos,tau,pi
S,R,E,I,G,M,V,L,A,F,T,C = ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic')
P='Salmon'
w.material(P,'wall',300,(.95,.49,.35))
mats[P]='/Game/Pryors/Art/Town/MI_Town_Wall_salmon'
name='SM_BeiraRio'
props=[]
def prop(key,x,y,z,yaw=0,scale=(1,1,1)):
    path=dest+key if key.startswith('SM_Market') else '/Game/Pryors/Environments/'+key
    props.append([path,x,y,z,yaw,*scale,False])
def solid(*bounds):
    w.hull('Market',*bounds)
def beam(a,b,r=3,k=I):
    bar(k,a,b,r,6)
def stairs(x0,x1,y0,y1,z0,n,west=False):
    def p(x,y,z):
        return (y,x,z) if west else (x,y,z)
    def ends(x):
        return [p(x,y0,z0),p(x,y1,0),p(x,y1,-360),p(x,y0,-360)]
    extrude(ends(x0),ends(x1),None,'Stairs')
    for j in range(n):
        a,b=y0+(y1-y0)*j/n,y0+(y1-y0)*(j+1)/n
        z=z0*(1-(j+1)/n)
        if west:B(S,a,b,x0,x1,-355,z)
        else:B(S,x0,x1,a,b,-355,z)
    for x in (x0+7,x1-7):
        beam(p(x,y0,z0+98),p(x,y1,98),3)
        for j in range(5):
            y=y0+(y1-y0)*j/4
            z=z0*(1-j/4)
            beam(p(x,y,z-4),p(x,y,z+98),2.6)
            if j<4:
                t=y+(y1-y0)/4
                a,b=p(x-4,y,z-10),p(x+4,t,z-z0/4+95)
                solid(a[0],b[0],a[1],b[1],a[2],b[2])
section('Granite podium')
B(S,-1825,1825,-568,667,-368,-6)
B(F,-1825,1825,-568,667,-6,0)
solid(-1825,1825,-568,667,-368,0)
stairs(-194,194,-896,-568,-298,17)
stairs(-194,194,896,667,-56,4)
stairs(-132,132,-1996,-1825,-108,7,True)
for sign in (-1,1):
    x=sign*1005
    B(S,x-815,x+815,-870,-568,-368,0)
    solid(x-815,x+815,-870,-568,-368,0)
    for a,b in [((x-812,-859),(x+812,-859)),((sign*1809,-859),(sign*1809,-568))]:
        for z in (14,88,102):beam((*a,z),(*b,z),2.2)
        n=round(math.dist(a,b)/22)
        for j in range(n+1):
            u,v=[p+(q-p)*j/n for p,q in zip(a,b)]
            beam((u,v,0),(u,v,102),2 if j%5==0 else 1.1)
        solid(a[0]-4,b[0]+4,a[1]-4,b[1]+4,0,102)
    for y in range(-820,-580,54):
        B(S,sign*196,sign*203,y,y+53,-340,5)
    for z in range(-320,-10,44):
        B(I,x-815,x+815,-870.6,-870,z,z+.65)
        for j in range(15):
            a=x-775+j*108+(z%3)*16
            B(I,a,a+.48,-870.5,-870,z,z+43)
section('Street bays')
for side,y in [(-1,-550),(1,650)]:
    B(P,-1810,1810,y-15,y+15,358,446)
    for z,d,h,k in [(362,40,9,S),(423,44,10,R),(439,54,9,S)]:
        B(k,-1822,1822,y-d/2,y+d/2,z,z+h)
    solid(-1810,1810,y-16,y+16,320,446)
    for s in (-1,1):
        solid(s*200,s*1810,y-16,y+16,0,360)
        for j in range(6):
            x=s*(220+316*j)
            B(P,x-22,x+22,y-20,y+20,0,430,2)
            for z,h,d,k in [(0,67,55,S),(67,9,58,S),(333,14,54,R),(348,10,61,S),(408,15,54,R)]:
                B(k,x-d/2,x+d/2,y-d/2,y+d/2,z,z+h,2)
            if j==5:continue
            mid=x+158*s
            B(S,mid-137,mid+137,y-16,y+16,0,49)
            B(R,mid-137,mid+137,y-21,y+21,49,56)
            B(V,mid-137,mid+137,y-1,y+1,56,358)
            for z in (56,103,265,350):
                B(I,mid-138,mid+138,y-6,y+6,z,z+6)
            for i in range(-3,4):
                t=mid+45*i
                B(I,t-1.6,t+1.6,y-5,y+5,57,356)
            for i in (-90,0,90):
                for a in range(12):
                    def arc(j):
                        return (mid+i+36*cos(tau*j/12),y+side*5,309+36*sin(tau*j/12))
                    beam(arc(a),arc(a+1),1.6)
    B(V,-198,198,y-1,y+1,293,358)
    for x in range(-192,193,32):B(I,x-2,x+2,y-5,y+5,290,360)
    for z in (287,350):B(I,-200,200,y-7,y+7,z,z+9)
    for s in (-1,1):
        B(I,s*191,s*200,y-8,y+8,0,290)
        B(S,s*200,s*265,y-32,y+32,0,460,3)
        B(P,s*209,s*256,y-34,y+34,69,401)
        B(R,s*190,s*275,y-38,y+38,405,429,3)
    B(P,-259,259,y-26,y+26,360,485)
    B(R,-274,274,y-31,y+31,475,489)
    def peak(v):
        return [(-275,v,489),(275,v,489),(0,v,591)]
    extrude(peak(y-24),peak(y+24),P)
    for s in (-1,1):
        beam((0,y,593),(s*286,y,486),29,S)
        beam((0,y+side*26,588),(s*282,y+side*26,483),6,R)
    # Relief shield, crenellated crown and three chevrons.
    def crest(v):
        return [(-29,v,546),(29,v,546),(25,v,512),(0,v,498),(-25,v,512)]
    extrude(crest(y+side*26),crest(y+side*32),S)
    for x in (-22,-11,0,11,22):B(S,x-4,x+4,y+side*26,y+side*34,545,555)
    for z in (508,518,528):
        for s in (-1,1):beam((0,y+side*34,z),(s*16,y+side*34,z+8),2.5,I)
section('Gables')
for s in (-1,1):
    x=s*1810
    for a,b in [(-550,-135),(135,650)]:
        B(P,x-15,x+15,a,b,0,450)
        B(S,x-20,x+20,a,b,0,71)
        solid(x-15,x+15,a,b,0,450)
    B(P,x-15,x+15,-135,135,300,450)
    solid(x-15,x+15,-135,135,300,450)
    for t in (-135,135):B(S,x-22,x+22,t-10,t+10,0,321)
    if s>0:
        B(V,x-1,x+1,-135,135,0,300)
        solid(x-5,x+5,-135,135,0,300)
        for t in (-129,-65,0,65,129):B(I,x-6,x+6,t-3,t+3,0,300)
        for z in (3,230,293):B(I,x-7,x+7,-135,135,z,z+7)
    for a,b in [(-507,-179),(186,594)]:
        B(I,x+s*16,x+s*22,a,b,104,311)
        for t in range(a+7,b-42,46):
            B(G,x+s*22,x+s*23,t,t+41,112,303)
        B(S,x+s*15,x+s*30,a-4,b+4,95,105)
    def apex(u):
        return [(u,-553,445),(u,653,445),(u,50,643)]
    extrude(apex(x-14),apex(x+14),P)
    for z in (423,443):B(S,x-25,x+25,-570,670,z,z+10)
    for j in range(-5,6):
        B(I,x+s*16,x+s*21,50+36*j-14,50+36*j+14,468,594-abs(j)*11)
section('Roof and trusses')
for s in (-1,1):
    y=50+s*630
    sloped(T,-1840,1840,50,y,664,454,16)
    sloped(R,-1834,1834,50,y,647,437,4)
    def end(x):
        return [(x,50,664),(x,y,454),(x,y,432),(x,50,642)]
    extrude(end(-1840),end(1840),None,'Roof')
    beam((-1840,y,449),(1840,y,449),9,I)
    for x in (-1740,-540,540,1740):
        beam((x,y,451),(x,y,0),5,I)
    for i in range(1,6):
        beam((-1815,50+s*i*100,641-i*33.33),(1815,50+s*i*100,641-i*33.33),5.5,M)
beam((-1845,50,662),(1845,50,662),11,T)
for x in (-1484,-1168,-852,-536,-220,220,536,852,1168,1484):
    beam((x,-549,414),(x,649,414),7)
    for s in (-1,1):
        beam((x,50,628),(x,50+s*595,429),7)
        for j in range(4):
            t=50+s*j*145
            beam((x,t,415),(x,t,627-j*48),3.7)
            beam((x,t,627-j*48),(x,t+s*145,415),3)
    B(I,x-12,x+12,38,62,404,438)
for x in (-1440,-960,-480,0,480,960,1440):
    for j in range(32):
        def pt(i,z):return (x+111*cos(i*tau/32),50+111*sin(i*tau/32),z)
        beam(pt(j,346),pt(j+1,346),5)
        beam(pt(j,341),pt(j+1,341),3,L)
        if j%8==0:beam(pt(j,350),(x,50,523),1.2)
    beam((x,50,523),(x,50,643),2)
section('Entry surround')
B(R,-195,195,-577,-575,365,466)
for z in (368,463):B(S,-195,195,-579,-577,z,z+3)
for s in (-1,1):
    for x in (280,950,1580):
        for z in (36,148,258,371):
            B(M,s*x-5,s*x+5,-570,-568,z,z+10)
    # Continuous handrail at the change in level beside the central steps.
    for y in (-555,655):
        B(I,s*184,s*191,y-12,y+12,0,292)
        for z in (96,196,276):B(M,s*181,s*194,y-14,y+14,z,z+7)
section('Fitted shops')
stock=json.loads((CM.parent/'Displays/manifest.json').read_text())['pieces']
for side in (-1,1):
    for j,x in enumerate((-1410,-1000,-590,590,1000,1410)):
        y=side*410
        if side==-1:
            for dx in (-100,100):
                key='SM_MarketFruit'
                prop(key,x+dx,y,0,90)
                solid(x+dx-100,x+dx+100,y-40,y+40,0,80)
                for i,(a,b,c) in enumerate(stock[key]['slots_cm']):
                    fruit=['Apple','Pear','Orange','Cabbage','Tangerine'][(i%9//3+j+(dx>0))%5]
                    prop('SM_MarketGoods_'+fruit,x+dx-b,y+a,c,90+i*11)
        else:
            B(I,x-198,x+198,360,447,0,12)
            B(C,x-196,x+196,363,444,12,99)
            B(S,x-200,x+200,357,451,99,106,3)
            solid(x-200,x+200,357,451,0,106)
            for dx in (-182,182):
                B(I,x+dx-3,x+dx+3,377,383,106,245)
            for z in (109,153,196):B(M,x-178,x+178,575,623,z,z+5)
            for k in range(3):
                for i in range(18):
                    if (i+k+j)%6:prop('SM_MarketBottle',x-158+i*18,600,114+43*k,15*i)
            prop('Homes/SM_KitchenPots' if j%2 else 'Homes/SM_KitchenThings',x,399,106,-90)
            B(C,x-198,x+198,625,633,0,240)
            solid(x-198,x+198,573,633,0,201)
        B(I,x-201,x+201,y-53,y+54,241,249)
        B(G if j%2 else I,x-199,x+199,y-52,y+53,249,284)
        B(L,x-155,x+155,y-20,y-12,239,241)
        for t in (-184,184):
            beam((x+t,y,284),(x+t,y,415),2.5)
            beam((x+t,y,414),(x+t,side*542,414),3)
        # Raised ceramic stall markers.
        for n in range(1+j):
            B(E,x-6*j+n*12-3,x-6*j+n*12+3,y-side*54,y-side*56,257,275)
section('Dining islands')
for s in (-1,1):
    for j in range(5):
        x=s*(345+247*j)
        for y in (0,-710):
            prop('Interiors/SM_Table',x,y,0,90)
            solid(x-70,x+70,y-38,y+38,0,76)
            for a in (-1,1):
                for dx in (-35,35):
                    prop('Homes/SM_KitchenChair',x+dx,y+60*a,0,-90*a+(j*7+dx)%13-6)
                    solid(x+dx-21,x+dx+21,y+60*a-21,y+60*a+21,0,87)
            prop('SM_MarketBottle',x+21,y,76)
            for a in (-1,1):
                bar(E,(x+27*a,y+14*a,76),(x+27*a,y+14*a,78),12,12)
                bar(M,(x+27*a+15,y+14*a-8,77),(x+27*a+15,y+14*a+8,77),1,5)
    for dx in (-74,74):
        prop('SM_MarketCooler',s*1740,dx+318,0,180 if s==1 else 0,(1,.72,1))
        solid(s*1700,s*1780,dx+246,dx+390,0,210)
        for i,(a,b,c) in enumerate(stock['SM_MarketCooler']['slots_cm']):
            if i%16<8:
                prop('SM_MarketGoods_'+['Milk','Water','Oil','Coffee'][i//16],s*(1740-a),dx+318-s*b*.72,c,180 if s==1 else 0)
# The relief is a proper name. Use the same physical letters in both languages.
bpy.ops.object.text_add()
ob=bpy.context.object
t=ob.data
t.body='BEIRA-RIO'
t.font=bpy.data.fonts.load(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
t.align_x=t.align_y='CENTER'
t.space_character=1.35
t.extrude=.016
t.resolution_u=4
bpy.ops.object.convert(target='MESH')
from mathutils import Vector
w.parts['Lettering'].append(([Vector((-p.co.x*1.35,5.78+p.co.z,4.13+p.co.y*.91)) for p in ob.data.vertices],
                             [tuple(f.vertices) for f in ob.data.polygons],I))
bpy.data.objects.remove(ob,do_unlink=True)
obj=w.mesh(name,[p for group in w.parts.values() for p in group])
w.select([obj])
bpy.ops.wm.save_as_mainfile(filepath=str(D/'BeiraRio.blend'),compress=True,relative_remap=True)
colliders=[w.mesh(f'UCX_{name}_{i:03d}',[entry],False) for i,(_,entry) in enumerate(w.solids)]
w.select([obj,*colliders])
bpy.ops.export_scene.fbx(filepath=str(D/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
used={m.name:mats[m.name] for m in obj.data.materials}
for path in list(used.values())+[p[0] for p in props]:
    assert (ROOT/'Content'/(path[6:]+'.uasset')).exists(),path
(D/'materials.json').write_text(json.dumps(used,indent=2))
(D/'placements.json').write_text(json.dumps(props,separators=(',',':')))
print('MARKET',len(obj.data.loop_triangles),len(colliders),len(props),obj.dimensions[:])


