import bpy,sys,json,math,runpy
from mathutils import Vector
from pathlib import Path
SOURCE=Path(__file__).resolve().parent
A=SOURCE.parent
D=SOURCE.parents[2]/'output/porto-h2-prep/Rooms'
D.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(A/'Pharmacy/surfaces'))
from surfaces import mat,span
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
exec((SOURCE/'check.py').read_text().split('if (out/')[0])
def block(name,key,x,y,z,w,d,h,angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x/100,y/100,z/100))
    o=bpy.context.object
    o.name=name
    o.dimensions=(w/100,d/100,h/100)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    m=o.data
    m.materials.append(mat(key))
    for f in m.polygons:
        a,b=(0,1) if abs(f.normal.z)>.5 else ((0,2) if abs(f.normal.y)>.5 else (1,2))
        for i in f.loop_indices:
            v=m.vertices[m.loops[i].vertex_index].co+o.location
            m.uv_layers.active.data[i].uv=(v[a]/span(key)[0],v[b]/span(key)[1]*(4 if key=='boards' else 1))
    o.rotation_euler.x=angle
    return o
for name,(a,b,c,d) in walls.items():
    if name.startswith(('end ','jamb ')):continue
    block(name,'plaster' if c-a!=20 or abs(a)<780 else 'render',(a+c)/2,(b+d)/2,150,c-a,d-b,300)
block('Floor','boards',0,0,-1,1600,1260,2)
for sign in (-1,1):
    for side in (-1,1):block('Edge','granite',side*475,sign*640,-1,650,20,2)
block('Foundation','granite',0,0,-12,1600,1260,20)
block('Ceiling','plaster',0,0,307,1600,1300,14)
for s in (-1,1):
    y=s*640
    block('Entrance head','granite',0,y,274,300,20,28)
    ramp=block('Stone threshold','granite',0,y,-2,300,20,4)
    for vertex in ramp.data.vertices:
        if vertex.co.z>0 and vertex.co.y*s>0:vertex.co.z-=.02
    block('Cornice','granite',0,s*645,294,1560,10,12)
    for t in (-1,1):
        block('Passage head','plaster',t*170,s*360,280,20,300,40)
        for k in (206,514):
            block('Oak jamb','wood',t*170,s*k,130,23,7,260)
        block('Oak header','wood',t*170,s*360,264,23,316,7)
        block('Baseboard','wood',t*159,s*100,6,2,200,12)
        block('Baseboard','wood',t*159,s*575,6,2,110,12)
        block('Baseboard','wood',t*480,s*11,6,600,2,12)
        block('Door surround','granite',t*165,y,144,30,20,288)
        block('Base course','plinth',t*480,s*648,22,600,4,44)
        for x,w in [(222,84),(480,152),(738,84)]:
            block('Pier','render',t*x,s*635,150,w,10,300)
        for x in (334*t,626*t):
            for z,h in [(45,90),(270,60)]:
                block('Infill','render',x,s*635,z,140,10,h)
            block('Pane','glass',x,y,165,140,2,150)
            for i in (-68,0,68):
                block('Casement','paint',x+i,y,165,5,10,150)
            for i in (92,185,238):
                block('Rail','paint',x,y,i,140,8,5)
            for i in (-1,1):
                block('Jamb','granite',x+i*75,s*645,165,10,10,150)
                block('Shutter','green',x+i*108,s*643,165,52,5,148)
                for j in range(12):
                    block('Louvre','green',x+i*108,s*648,103+j*11,44,2,6,.22*s)
            for z in (86,244):
                block('Lintel','granite',x,y,z,162,20,8)
    block('Roof','roof',0,s*325,413,1560,math.hypot(650,202),10,-s*math.atan2(202,650))
    g=block('Gable','render',s*790,0,411,20,1300,194)
    for v in g.data.vertices:
        if v.co.z>0:v.co.y*=.001
    for i in (-1,1):
        block('Verge','granite',s*790,i*325,409,20,math.hypot(650,202),16,-i*math.atan2(202,650))
        block('Skirting','wood',s*779,i*320,6,2,620,12)
block('Ridge','roof',0,0,515,1600,22,16)
block('Chimney','render',540,-180,495,90,66,170)
block('Cap','granite',540,-180,581,106,82,12)
bounds={}
def prop(n,x,y,deg,z=0):
    path=A/'Interiors'/n/'final'/('SM_'+n+'_LOD0.glb')
    if not path.exists():path=A/'Homes/pieces'/n/('SM_'+n+'_LOD0.glb')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(path))
    obs=list(bpy.context.selected_objects)
    parent=bpy.data.objects.new(n,None)
    sc.collection.objects.link(parent)
    for o in obs:
        if not o.parent:o.parent=parent
    parent.rotation_euler.z=math.radians(deg)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(v) for o in obs if o.type=='MESH' for v in o.bound_box]
    lo,hi=[Vector([op(p[i] for p in pts) for i in range(3)]) for op in (min,max)]
    parent.location=(x/100-(hi.x+lo.x)/2,y/100-(hi.y+lo.y)/2,z/100-lo.z)
    w,d,h=(hi-lo)*100
    print('SIZE',n,round(w),round(d),round(h))
    if z==0 and n!='LivingRug':bounds[parent.name]=[round(v,2) for v in (x-w/2,y-d/2,x+w/2,y+d/2)]
placements=[
 ('DrawerChest',-300,-40,90),('SmallSafe',-300,38,-90),('Wardrobe',300,48,-90),
 ('Sofa',-722,-310,180),('LivingRug',-580,-310,0),('LivingLowTable',-556,-310,0),
 ('LivingThings',-556,-311,0,42),('HomeDrumLamp',-556,-310,0,182),
 ('LivingArmchair',-579,-503,-75),('HomeFloorLamp',-730,-453,0),('HomePlant',-731,-567,0),
 ('LivingCabinet',-561,-46,90),('HomeTelevision',-561,-46,90,50),
 ('HomePictureBay',-778,-308,180,118),('HomePictureBoat',-390,-12,90,125),
 ('Nightstand',-735,-145,180),('HomeClock',-186,-95,0,165),
 ('Desk',-730,320,180),('KitchenChair',-636,316,0),('LivingThings',-730,332,0,76),
 ('FilingCabinet',-730,185,180),('LivingSideboard',-520,52,-90),
 ('LivingShelfThings',-520,52,-90,95),('HomePictureBay',-778,323,180,125),
 ('HomePlant',-723,555,0),('LivingArmchair',-545,552,65),('HomeFloorLamp',-635,569,0),
 ('LivingRug',-535,288,90),('HomeDrumLamp',-716,320,0,182),
 ('Counter',738,-220,0),('Counter',738,-404,0),('KitchenCabinet',761,-220,0,161),
 ('KitchenCabinet',761,-310,0,161),('KitchenFood',744,-223,0,105),('KitchenPots',736,-405,0,105),
 ('Fridge',737,-550,0),('Table',557,-230,0),('KitchenFood',557,-230,0,76),
 ('HomePendant',557,-230,0,178),('KitchenChair',621,-228,0),('KitchenChair',492,-237,180),
 ('KitchenChair',553,-320,-90),('KitchenChair',546,-136,90),('DrawerChest',470,-595,-90),
 ('KitchenOven',742,-78,0),('HomeCalendar',425,-11,90,133),('HomeClock',555,-12,90,166),
 ('HomePlant',244,-565,0),('LivingSideboard',396,-50,90),('KitchenThings',384,-50,90,95),
 ('Bed',665,175,0),('Nightstand',745,270,0),('HomeFloorLamp',740,330,0),
 ('DrawerChest',482,595,90),('HomePlant',727,566,0),('LivingRug',589,353,90),
 ('LivingArmchair',282,557,45),('HomePictureBoat',778,133,0,117),('HomePictureBottle',778,205,0,117),
 ('LivingSideboard',560,50,-90),('LivingThings',553,50,-90,95),
 ('HomePictureBay',557,12,-90,177),('HomeDrumLamp',658,175,0,182)]
for item in placements:prop(*item)
for t in (-1,1):
    prop('HomeSwitch',t*159,185,0 if t>0 else 180,113)
    prop('HomePictureBoat' if t>0 else 'HomePictureBottle',t*158,0,0 if t>0 else 180,120)
(D/'bounds.json').write_text(json.dumps(bounds,indent=2))
runpy.run_path(str(SOURCE/'check.py'))
for family in ('HomeKitchen','HomeLiving'):
    m=bpy.data.materials['M_'+family]
    for o in sc.objects:
        for slot in o.material_slots:
            if slot.material and slot.material.name.startswith(m.name):slot.material=m
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def tex(tag):
        n=nt.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(str(A/'Homes/sheets'/('T_'+family+'_'+tag+'.png')))
        if tag!='BaseColor':n.image.colorspace_settings.name='Non-Color'
        return n.outputs[0]
    link=nt.links.new
    link(tex('BaseColor'),bs.inputs['Base Color'])
    normal=nt.nodes.new('ShaderNodeNormalMap')
    link(tex('Normal'),normal.inputs['Color'])
    link(normal.outputs[0],bs.inputs['Normal'])
    separate=nt.nodes.new('ShaderNodeSeparateColor')
    link(tex('ORM'),separate.inputs[0])
    link(separate.outputs[1],bs.inputs['Roughness'])
    bs.inputs['Metallic'].default_value=0
bpy.ops.export_scene.gltf(filepath=str(D/'H2.glb'),export_tangents=True)
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.76,.9,1)
bpy.ops.object.light_add(type='SUN',rotation=(.45,-.55,-.25))
bpy.context.object.data.energy=2.4
for x in (-5,0,5):
    for y in (-3.4,3.4):
        bpy.ops.object.light_add(type='AREA',location=(x,y,2.94))
        l=bpy.context.object.data
        l.energy=145
        l.size=3
        l.color=(1,.94,.85)
block('Study ground','sidewalk',0,0,-4,3800,3200,4)
bpy.ops.object.camera_add()
sc.camera=bpy.context.object
bpy.context.preferences.filepaths.save_version=0; sc.render.engine='CYCLES'
sc.cycles.samples=7
sc.cycles.use_denoising=True
sc.render.resolution_x=1152
sc.render.resolution_y=720
sc.render.resolution_percentage=100
def view(name,pos,target,lens):
    c=sc.camera
    c.location=pos
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    sc.render.filepath=str(D/(name+'.png'))
    if name=='Living':
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'H2.blend'))
    bpy.ops.render.render(write_still=True)
view('Living',(-2.08,-5.27,1.65),(-5.84,-2.36,1.28),20)
view('Kitchen',(2.1,-5.25,1.65),(6.1,-2.3,1.21),20)
view('Bedroom',(2.1,4.78,1.65),(6.1,1.92,1.16),21)
view('Hall',(-.4,-5.96,1.65),(.16,1.4,1.44),20)
view('Study',(-2.12,4.99,1.65),(-6.43,2.77,1.2),20)
