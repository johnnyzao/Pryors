"""Build a static Corner Market stock set in Blender 4.5, centred on the shop origin."""
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REG = json.loads((HERE/'regions.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine='CYCLES'
sc.unit_settings.system='METRIC'
mat=bpy.data.materials.new('CornerStock')
mat.use_nodes=True
mat.use_backface_culling=True
tree=mat.node_tree
shader=tree.nodes['Principled BSDF']
shader.location=(40,100)
connect=tree.links.new


def sampler(name,y,data):
    t=tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(HERE/f'T_CornerStock_{name}.png'))
    t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'
    t.location=(-720,y)
    return t


base=sampler('BaseColor',480,False)
norm=sampler('Normal',-245,True)
orm=sampler('ORM',120,True)
connect(base.outputs[0],shader.inputs['Base Color'])
sep=tree.nodes.new('ShaderNodeSeparateColor')
sep.location=(-320,130)
connect(orm.outputs[0],sep.inputs[0])
connect(sep.outputs[1],shader.inputs['Roughness'])
connect(sep.outputs[2],shader.inputs['Metallic'])
normal=tree.nodes.new('ShaderNodeNormalMap')
normal.location=(-320,-200)
connect(norm.outputs[0],normal.inputs['Color'])
connect(normal.outputs[0],shader.inputs['Normal'])
output=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
output.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
occlusion=tree.nodes.new('ShaderNodeGroup')
occlusion.node_tree=output
occlusion.location=(-315,440)
connect(sep.outputs[0],occlusion.inputs[0])
front=(0,1)
left=(-1,0)
right=(1,0)
def put(x,y,direction=front,slope=0):
    global origin,face,grade
    origin=(x,y)
    face=direction
    grade=slope


def basis(x,y,z):
    dx,dy=face
    return (dy*x+dx*y,-dx*x+dy*y,z)


def pos(point):
    x,y,z=point
    px,py,pz=basis(x,y,z-grade*y)
    return Vector(((origin[0]+px)*.01,-(origin[1]+py)*.01,(4+pz)*.01))


def vector(normal):
    x,y,z=normal
    a,b,c=basis(x,y+z*grade,z)
    return Vector((a,-b,c)).normalized()


quad=((0,1),(1,1),(1,0),(0,0))
def poly(label,points,normal,uv=quad,smooth=None):
    if len(points)>4:
        # Convex caps must be triangles for MikkTSpace, including in the packed scene.
        for i in range(1,len(points)-1):
            ids=(0,i,i+1)
            poly(label,[points[j] for j in ids],normal,[uv[j] for j in ids])
        return
    x,y,w,h=REG[label]
    pts=[pos(q) for q in points]
    ns=[vector(q) for q in smooth] if smooth else [vector(normal)]*len(pts)
    coords=[((x+u*w)/1024,1-(y+v*h)/2048) for u,v in uv]
    if (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(vector(normal)) < 0:
        pts.reverse()
        ns.reverse()
        coords.reverse()
    index=len(vertices)
    vertices.extend(pts)
    normals.extend(ns)
    uvs.extend(coords)
    faces.append(tuple(range(index,index+len(pts))))


def block(x,y,z,w,d,h,skin,*,front=None,top=None,side=None,back=None,skip='',taper=1):
    """From bottom centre. Local Y points towards the customer."""
    l,r=x-w/2,x+w/2
    b,f=y-d/2,y+d/2
    a,k=y-d*taper/2,y+d*taper/2
    t=z+h
    if 'f' not in skip:
        poly(front or skin,[(l,f,z),(r,f,z),(r,k,t),(l,k,t)],(0,1,0))
    if 'b' not in skip:
        poly(back or skin,[(r,b,z),(l,b,z),(l,a,t),(r,a,t)],(0,-1,0))
    if 'l' not in skip:
        poly(side or skin,[(l,b,z),(l,f,z),(l,k,t),(l,a,t)],(-1,0,0))
    if 'r' not in skip:
        poly(side or skin,[(r,f,z),(r,b,z),(r,a,t),(r,k,t)],(1,0,0))
    if 't' not in skip:
        poly(top or skin,[(l,k,t),(r,k,t),(r,a,t),(l,a,t)],(0,0,1))
    if 'd' not in skip:
        poly(skin,[(l,b,z),(r,b,z),(r,f,z),(l,f,z)],(0,0,-1))


def lathe(x,y,z,levels,n,materials,lid,rotation=0,fruit=False):
    """Counter-clockwise angular run on a turned cover with the print centred at its front."""
    angles=[math.tau*(i/n-.5) for i in range(n+1)]
    dirs=[(math.sin(a+rotation),math.cos(a+rotation)) for a in angles]
    def ring(r,z1):
        return [(x+dx*r,y+dy*r,z+z1) for dx,dy in dirs]
    for j,((r,h),(q,k)) in enumerate(zip(levels,levels[1:])):
        lower,upper=ring(r,h),ring(q,k)
        lab=materials[j]
        slope=(r-q)/(k-h)
        grad=[(dx,dy,slope) for dx,dy in dirs]
        if fruit:
            mid=levels[-1][1]*.5
            lower_n=[(dx*r,dy*r,h-mid) for dx,dy in dirs]
            upper_n=[(dx*q,dy*q,k-mid) for dx,dy in dirs]
        for i in range(n):
            a,b=i/n,(i+1)/n
            if lab in products:
                a,b=max(.01,(a-.25)*2),min(.99,(b-.25)*2)
                if b-a<.02:
                    a,b=(0,.06) if i<n/2 else (.94,1)
            u1,u2=(1-j/(len(levels)-1),1-(j+1)/(len(levels)-1)) if fruit else (1,0)
            ns=([lower_n[i],lower_n[i+1],upper_n[i+1],upper_n[i]] if fruit else
                [grad[i],grad[i+1],grad[i+1],grad[i]])
            poly(lab,[lower[i],lower[i+1],upper[i+1],upper[i]],grad[i],
                 [(a,u1),(b,u1),(b,u2),(a,u2)],ns)
    r,h=levels[-1]
    poly(lid,ring(r,h)[:-1],(0,0,1),[(.5+.49*u,.5-.49*v) for u,v in dirs[:-1]])


products=list(REG)[:32]
tin={'Beans','Peas','Tuna','Tomato','Olives','Sardines','Ale','Lager','Soda'}
bags={'Rice','Flour','Crisps','Sugar','Lentils'}
bottles={'Red':'gbottle','White':'gbottle','Cola':'bbottle','Water':'frost','Lemon':'amber','Oil':'amber'}
heights={'Rice':19,'Flour':20,'Milk':22,'Cream':16,'Orange':22,'Apple':22,'Sugar':16,
         'Tuna':10,'Sardines':11,'Tea':14,'Coffee':16,'Crisps':24,'Salt':15,'Oil':28,'Pasta':24}


def stock(u,v,z,span,choice,rand,depth_limit,paired=True,airy=False):
    """One merchandising group, occasional sold-through lanes, one deep row at medium distance."""
    is_bottle=choice in bottles
    is_tin=choice in tin
    is_bag=choice in bags
    pitch=(10.8 if is_bottle else 10.1 if is_tin else 14.8 if is_bag else 12.6)
    count=max(1,int(span/pitch))
    pitch=span/count
    unit=min(pitch*.89,9.1 if is_bottle or is_tin else 14 if is_bag else 13.8)
    d=unit if is_bottle or is_tin else min(10.0,unit*.8)
    h=heights.get(choice,27 if is_bottle else 14 if is_tin else 21)
    group=rand.uniform(.92,1.02)
    for i in range(count):
        x=u-span/2+pitch*(i+.5)
        rows=2 if paired and (depth_limit>2*d+5) else 1
        withdrawn=rand.random() < (.24 if airy else .07)
        jitter=rand.uniform(-.45,.45)
        for row in range(rows):
            turn=rand.uniform(-.29,.29)
            offset=rand.uniform(0,1.6)
            hh=h*group*(rand.uniform(.92,1) if is_bag else 1)
            y=v-d/2-row*(d+2.6)-offset
            if (not row and withdrawn) or (row and lod>0 and not withdrawn):
                continue
            xx=x+jitter
            if lod==2 or (row and not (is_bottle or is_tin)) or (lod==1 and not is_bottle):
                thick=(d if row or lod!=2 else min(depth_limit-3,d*1.65))
                block(xx,y-(thick-d)/2,z,unit,thick,hh*.93,'card',front=choice,top='lid' if is_tin else 'card',
                      side=choice,skip='db' if lod==2 or row else 'd',taper=.34 if is_bag else .7 if is_bottle else 1)
            elif is_bottle:
                skin=bottles[choice]
                n=8 if lod==0 and not row else 6
                rad=unit/2
                if lod==0 and not row:
                    levels=[(rad,0),(rad,hh*.17),(rad,hh*.57),(rad*.93,hh*.68),(rad*.42,hh*.8),(rad*.42,hh*.92),(rad*.46,hh)]
                    bands=[skin,choice,skin,skin,skin,'tin' if choice=='Water' else 'black']
                else:
                    levels=[(rad,0),(rad,hh*.65),(rad*.46,hh*.79),(rad*.46,hh)]
                    bands=[choice,skin,skin]
                lathe(xx,y,z,levels,n,bands,bands[-1],turn)
            elif is_tin:
                rad=unit/2
                if row:
                    lathe(xx,y,z,[(rad,0),(rad,hh)],6,[choice],'lid',turn)
                else:
                    lathe(xx,y,z,[(rad*.96,0),(rad,.55),(rad,hh-.55),(rad*.97,hh)],8,['tin',choice,'tin'],'lid',turn)
            else:
                block(xx,y,z,unit,d,hh,'card',front=choice,top='card',side='side',back=choice,
                      skip='d',taper=.22 if is_bag else 1)
                if is_bag and lod==0:
                    block(xx,y,z+hh,unit,1.5,.8,'brown',skip='d')


def fill(width,depth,y,z,sku,seed,paired=True,airy=False,centre=0):
    rand=random.Random(seed)
    chunks=len(sku)
    free=width-5
    for i,kind in enumerate(sku):
        if not kind:
            continue
        span=free/chunks
        stock(centre-free/2+span*(i+.5),y+depth/2-2,z,span,kind,rand,depth,paired,airy)


def deck(width,depth,y,z,skin='enamel',rail='rail',x=0):
    block(x,y,z-2.8,width,depth,2.8,skin,front=rail,back='bar',skip='d' if lod==2 else '')


def collision(x,y,w,d,h,z=0):
    boxes.append([x,y,4+z+h/2,w,d,h])


def aisle(x,y,w,d,seed):
    collision(x,y,w,d,132)
    levels=[12,43,73,103]
    cap=29
    length=d-cap
    center=y-cap/2
    bays=3 if length>230 else 2
    width=length/bays
    put(x,center)
    block(0,0,1,w-5,length-4,8.2,'char',front='flute',skip='d')
    for s in (-1,1):
        for q in (-1,1):
            block(s*(w/2-6),q*(length/2-7),0,4,5,1,'black',skip='dt')
    for bay in range(bays):
        cy=center-length/2+width*(bay+.5)
        put(x,cy,right)
        block(0,0,9.2,width-.12,3,111,'panel',side='char',top='bar',skip='d')
        for s in (-1,1):
            put(x,cy,(s,0))
            for j,z in enumerate(levels):
                depth=w/2-1.6-1.5*j
                dy=1.5+depth/2
                deck(width-.14,depth,dy,z,'enamel','bar' if (j+bay)%2 else 'rail')
                kind=assortment[(seed+bay*4+j+(7 if s<0 else 0))%len(assortment)]
                fill(width-2,depth,dy,z,kind,1000*seed+bay*100+j*10+s)
        if lod<2:
            for s in (-1,1):
                put(x,cy+width/2-1.4)
                block(s*2.15,0,12,1,2.4,109,'char',front='zinc',skip='d')
    put(x,y+d/2-cap/2)
    block(0,0,0,w-7,cap-4,9.2,'char',front='flute',skip='d')
    block(0,-cap/2+1.4,9.2,w-1,2.8,113,'enamel',front='panel',back='panel',skip='d')
    for s in (-1,1):
        block(s*(w/2-1.5),-cap/2+2,9.2,3,5,120,'zinc',front='post',skip='d')
    types=[['Water'],['Oil'],['Tuna','Beans'],['Crisps','Pasta']] if x<0 else [['Coffee','Milk'],['Peas','Sardines'],['Sugar','Rice'],['Oats','Salt']]
    for j,z in enumerate([12,45,78,108]):
        deck(w-.3,cap-3,1.5,z,'enamel','bar')
        fill(w-3,cap-3,1.5,z,types[j],340+seed*3+j,False)


assortment=[
    ['Rice','Flour','Sugar'],['Pasta','Oats','Biscuits'],['Tomato','Beans','Peas'],
    ['Salt','Oil','Olives'],['Tuna','Sardines','Tuna'],['Coffee','Tea','Cocoa'],
    ['Cream','Milk','Milk'],['Lentils','Rice','Corn'],['Oats','Crisps','Pasta'],
    ['Soda','Lager','Ale'],['Milk','Orange','Apple'],['Oil','Water','Lemon'],
    ['Beans','Tomato','Lentils'],['Salt','Sugar','Flour'],['Lemon','Tea','Soda'],
]


def pantry(x,y,w,d,n,dir,seed):
    put(x,y,dir)
    collision(x,y,d if dir==right else w,w if dir==right else d,192)
    width=w/n
    for i in range(n):
        xx=x if dir==right else x-w/2+width*(i+.5)
        yy=y-w/2+width*(i+.5) if dir==right else y
        put(xx,yy,dir)
        block(0,0,0,width-2,d-3,8.2,'char',front='flute',skip='d')
        block(0,-d/2+1.5,8.2,width-.2,3,180.8,'enamel',front='panel',skip='dt')
        for s in (-1,1):
            block(s*(width/2-1.6),-d/2+5,8.2,3,4,180.8,'char',front='post',skip='dt')
        for j,z in enumerate([11,46,81,116,151,192]):
            depth=d-7-(0 if j in (0,5) else 4)
            deck(width-.2,depth,depth/2-d/2+7,z,'wood' if (j==5 or seed==11) else 'enamel','bar' if j%2 else 'rail')
            if j==5:
                continue
            kind=assortment[(seed+5*i+j)%len(assortment)]
            if seed==11:
                kind=[['Ale','Lager'],['White','Red'],['Red','White'],['Soda','Cola'],['Lager','Ale']][j]
            fill(width,depth,depth/2-d/2+7,z,kind,250+seed*7+j+i*12,False,True)
        if lod==0 and i==n-1:
            block(-width*.28,0,192,width*.31,28,21,'card',front='case',top='case',skip='d')


def cooler():
    put(116,-385)
    collision(116,-385,230,78,222)
    block(0,-1,0,226,76,6,'black',skip='dt')
    block(0,-1,6,230,76,29,'char',front='grille',skip='d')
    block(0,-1,198,230,76,24,'char',front='black')
    block(0,37.4,200,225,.8,19,'char',skip='b')
    block(0,-36,35,221,6,163,'char',front='flute',skip='dt')
    for s in (-1,1):
        block(s*112,0,35,6,78,163,'char',front='black',skip='dt')
    for i in range(4):
        x=(i-1.5)*54.5
        for j,z in enumerate([36,68,100,132,164]):
            block(x,-1,z-1,54.2,63,1,'bar',front='zinc')
            kind=[['Water','Water','Milk','Cream','Water'],['Apple','Soda','Lager','Lager','Water'],
                  ['Cola','Cola','Cola','Ale','Cola'],['Orange','Lemon','Soda','Orange','Lemon']][i][j]
            fill(54,50,5,z,[kind],883+i*16+j,True,centre=x)
        block(x,31.7,194,51.5,5,3.8,'light',skip='t')
        block(x,35,35,54,4,4,'black',skip='d')
        if lod<2:
            for j in (1,2,3,4):
                block(x,30.9,32+32*j,54,1.6,3,'rail',front='bar',skip='b')
    for i in range(5):
        x=(i-2)*54.5
        block(x,35.6,35,3.5,6.6,163,'black',front='char',skip='dt')
        if i in (1,3) and lod<2:
            for s in (-1,1):
                block(x+s*2.8,37.5,92,1.7,2.8,43,'zinc',front='bar')


def window(x,seed):
    w=322
    put(x,404)
    collision(x,404,w,38,124)
    block(0,0,0,w-1,34,60,'sage',front='wood',back='wood',skip='dt')
    for k in range(3):
        put(x+(k-1)*w/3,404)
        for j,z in enumerate((62.8,96.8)):
            deck(w/3-.16,38,0,z,'wood','bar')
            kind=assortment[(seed+2*k+j)%len(assortment)]
            if seed==5 and k==2:
                kind=['Milk','Salt','Milk']
            if seed==5 and k==1 and not j:
                kind=['Water','Water']
            fill(w/3-2,38,0,z,kind,seed*6+4*k+j,True)
        for s in (-1,1):
            block(s*(w/6-1.25),-17,62.8,2,3.6,31.2,'char',skip='dt')


def rack():
    put(568,112,left)
    collision(568,112,22,208,92,121)
    for s in (-1,0,1):
        block(100*s,-9,121,3.5,4,92,'char',front='post')
    for j,z in enumerate((129,160,191)):
        deck(208,18,2,z,'wood','bar')
        fill(198,18,2,z,[['Tea','Coffee',None,'Sugar'],['Biscuits',None,'Coffee','Salt'],
            ['Tea','Tea','Cocoa',None]][j],980+j,False,True)
        if lod==0:
            for dz in (3,8):
                block(0,10.5,z+dz,208,.75,.75,'zinc')
            for i in range(-8,9):
                block(i*12.7,10.25,z,.55,.55,8.3,'zinc',skip='d')


def crate(w,d,h,bottom):
    for s in (-1,1):
        for k in (-1,1):
            block(s*(w/2-4),k*(d/2-3),bottom,4,3.8,h,'walnut',skip='d')
    steps=3 if lod==0 else 2 if lod==1 else 1
    for j in range(steps):
        z=bottom+j*h/steps
        height=h/steps-(1.4 if j<steps-1 else .25)
        for s in (-1,1):
            block(0,s*(d/2-.75),z,w,1.5,height,'wood',top='brown')
            block(s*(w/2-.85),0,z,1.7,d-3,height,'wood',top='brown')


def orchard():
    collision(-316,501,280,78,107)
    for x,w,base,skin in [(-411,88,67,1),(-338,56,53,0),(-281,56,53,2),(-214,76,65,6)]:
        put(x,501)
        if x in (-411,-214):
            for i in (0,1):
                crate(w-1,69,base/2,i*base/2)
        else:
            s=-1 if x==-338 else 1
            block(s*(w*.5-4),0,0,4,65,base-3,'wood',skip='dt')
            block(0,0,base-3,w,70,3,'wood',front='brown')
        # Back foot and two cleats support each raised rear lip.
        for s in (-1,1):
            block(s*(w/2-5),-30,base,4,4,16.3,'walnut',skip='dt')
        put(x,501,front,.25)
        bottom=base+8.8
        block(0,0,bottom,w,70,3,'wood',front='brown')
        for s in (-1,1):
            block(s*(w/2-1),0,bottom+3,2,70,13,'wood',top='brown')
            block(0,s*34,bottom+3,w-4,2,10,'wood',top='brown')
        rand=random.Random(abs(x))
        columns=4 if skin==6 else 7 if skin==1 else 5
        rows=4 if skin==6 else 6
        step_x=(w-5)/columns
        step_y=64/rows
        radius=min(step_x,step_y)*.485
        for j in range(rows):
            for i in range(columns):
                xx=(i-(columns-1)/2)*step_x+rand.uniform(-.35,.35)
                yy=(j-(rows-1)/2)*step_y+rand.uniform(-.33,.33)
                r=radius*rand.uniform(.93,1.025)
                label='fruit'+str(skin)
                n=(8,5,4)[lod]
                profile=[(.52*r,0),(.93*r,.44*r),(r,.99*r),(.81*r,1.50*r),(.36*r,1.73*r)]
                if lod:
                    profile=[(.84*r,0),(.98*r,r),(.45*r,1.73*r)]
                if lod==2:
                    profile=[(r,0),(.63*r,1.73*r)]
                turn=rand.random()*6
                lathe(xx,yy,bottom+3,profile,n,[label]*4,label,turn,True)
                if lod==0 and skin in (0,2):
                    block(xx,yy,bottom+3+1.73*r,.38,.38,1.1,'fruit7',skip='d')
                if lod==0 and skin==6:
                    for m in range(7):
                        a=m*.90+turn
                        u,v=math.sin(a),math.cos(a)
                        z=bottom+3+r*.78
                        def leaf(radius,tangent,height):
                            return (xx+r*(u*radius+v*tangent), yy+r*(v*radius-u*tangent), z+r*height)
                        fold=rand.uniform(.86,1.05)
                        poly('fruit2' if m%3==0 else 'fruit6',
                            [leaf(1.02,0,0),leaf(.72,.42,.71),leaf(.25,.15,fold),leaf(.8,-.4,.69)],
                            (u,v,1))
    put(-308,503)
    block(0,0,0,40,52,29,'sage',front='bin',side='bin',top='deep',skip='d')
    block(0,0,27,42,54,2.5,'sage',top='deep',skip='d')


def build():
    aisle(-242,30,94,310,1)
    aisle(146,-30,82,216,6)
    pantry(-550,172,324,54,3,right,3)
    pantry(-550,-248,116,54,1,right,11)
    pantry(323,-396,166,56,2,front,9)
    cooler()
    window(-325,0)
    window(325,5)
    rack()
    orchard()


def export(name, glb, level):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',[x for v in uvs for x in v])
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.normals_split_custom_set(normals)
    obj=bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    totals=sum(len(f)-2 for f in faces)
    print(name,totals,'triangles')
    bpy.ops.export_scene.fbx(filepath=str(HERE/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',
        bake_anim=False,add_leaf_bones=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        path_mode='STRIP')
    bpy.ops.export_scene.gltf(filepath=str(HERE/f'{glb}.glb'),use_selection=True,
        export_tangents=True,export_image_format='AUTO',export_apply=False)
    obj.select_set(False)
    obj.hide_render=level>0
    obj.hide_set(level>0)
    return {'level':level,'triangles':totals,'vertices':len(vertices),'file':name+'.fbx'}


if '--rows' in sys.argv:
    # Removable dressing follows the existing shelf animation, one mesh per free board.
    # X faces the room. Keep every base at zero and the whole run inside the shelf.
    lod=0
    put(0,0,right)
    for i, labels in enumerate((('Oil','Olives','Tomato'), ('Tea','Coffee','Cocoa'),
                                ('Milk','Oats','Rice'), ('Beans','Lentils','Pasta'))):
        vertices,faces,normals,uvs,boxes=[],[],[],[],[]
        fill(104,35,0,-4,labels,729+i)
        assert all(abs(v.x)<.22 and abs(v.y)<.52 and -.0001<=v.z<.31 for v in vertices)
        name=f'SM_MarketRow{i}'
        export(name,name,0)
    # Deliberately skip saving the stock file during a row-only build.
    raise SystemExit(0)

report=[]
for lod in range(3):
    vertices,faces,normals,uvs,boxes=[],[],[],[],[]
    build()
    name='SM_CornerStock'+(f'_LOD{lod}' if lod else '')
    report.append(export(name,f'SM_CornerStock_LOD{lod}',lod))
bpy.context.view_layer.objects.active=bpy.data.objects['SM_CornerStock']
sc.render.resolution_percentage=100
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'CornerStock.blend'))
manifest={'materials':{'CornerStock':{'base':'T_CornerStock_BaseColor.png',
    'normal':'T_CornerStock_Normal.png','orm':'T_CornerStock_ORM.png'}},'boxes':boxes,'levels':report}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
