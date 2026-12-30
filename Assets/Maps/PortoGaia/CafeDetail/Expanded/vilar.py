"""Lot 360 wider fitted ground floor. Original project stock, UV islands and pivot."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from service import *
# Wall casing, frames, floor and jointed window reveals
box('wood',-600,780,-2.5,3698,1558,5,True)
box('plaster',-600,780,395,3698,1558,10,True)
box('plaster',-600,1547,195,3650,24,390,True)
for x in (1237,):
    box('plaster',x,785,195,24,1548,390,True)
    box('azulejo',x-(14 if x>0 else -14),780,64,4,1510,128)
    box('wood',x-(16 if x>0 else -16),780,130,6,1510,5)
    box('iron',x-(16 if x>0 else -16),780,5,6,1510,10)
box('azulejo',-600,1534,67,3650,4,134)
box('wood',-600,1531,136,3650,6,5)
# Reuse the stock left-wall blocker for the first section of the new side opening.
boxes.insert(3,[-2437,408,195,24,784,390])
for y,d in ((408,784),(1309.5,499)):
    box('plaster',-2437,y,195,24,d,390)
    box('azulejo',-2424,y,65,4,d,130)
    box('wood',-2420,y,131,5,d,5)
    box('iron',-2420,y,5,6,d,10)
for y in (786,1074):
    box('granite',-2437,y,145,39,28,290)
    box('green',-2437,y,136,43,9,272)
box('granite',-2437,930,328,31,266,126)
box('green',-2437,930,269,41,266,8)
def joint(x,y,w,d):
    face('iron',[(x-w/2,y-d/2,.055),(x+w/2,y-d/2,.055),(x+w/2,y+d/2,.055),(x-w/2,y+d/2,.055)])
for y in range(38,1535,18):
    for j in range(10):joint(-2242+j*365,y,365,.23)
for j,y in enumerate(range(29,1528,18)):
    for x in range(-2420+(j*93)%240,1220,240):joint(x,y,.22,17.9)
box('granite',-769.5,17.4,22,3359,31.2,44)
boxes.extend([[-769.5,17,150,3359,32,300],[1209.5,17,150,79,32,300],[-600,17,345,3698,32,90]])
box('render',-600,21,345,3698,22,90)
for x,w in [(-2409.5,79),(-2009.5,79),(-1609.5,79),(-1209.5,79),(-660,48),(-140,48),(380,48),(885,50),(1209.5,79)]:
    box('granite',x,20,150,w,34,300)
    for z in [12,288]: box('granite',x,20,z,w+min(4,2*(1849-abs(x+600))-w),39,22)
    for z in range(44,280,42):box('iron',x,2.9,z,w,.3,.45)
for a,b in [(-2370,-2049),(-1970,-1649),(-1570,-1249),(-1170,-684),(-636,-164),(-116,356),(404,860),(910,1170)]:
    mid=(a+b)/2
    for x in ([a-3,b+3] if a==910 else [a+3,b-3]):box('iron',x,20,150,6,13,300)
    for z in [246,296]:box('iron',mid,20,z,b-a,13,8)
    if a<910:
        box('granite',mid,20,45,b-a,38,5)
        box('iron',mid,20,51,b-a,12,7)
        for x in [mid-(b-a)/6,mid+(b-a)/6]:box('iron',x,20,174,5,10,242)
        box('glass',mid,20,148,b-a-12,1,188)
    box('glass',mid,20,271,b-a-12,1,42)
for z in [303,378]:box('granite',-600,19,z,3698,36,9)
box('fascia',-600,8,340,3670,9,65)
for z in [311,369]:box('steel',-600,3,z,3660,2,1.3)
# Raised metal lettering, outside view along +Y.
bpy.ops.object.text_add()
ob=bpy.context.object
t=ob.data;t.body='CAFÉ VILAR';t.align_x='CENTER';t.align_y='CENTER'
t.font=bpy.data.fonts.load(str(E.parent/'Interface/Fonts/BarlowCondensed-Bold.ttf'))
t.space_character=1.38;t.extrude=.016;t.bevel_depth=0;t.bevel_resolution=0;t.resolution_u=4
bpy.ops.object.convert(target='MESH')
for f in ob.data.polygons:
    pts=[ob.data.vertices[i].co for i in f.vertices]
    face('paint',[(-600-p.x*130,2.28-p.z*60,337+p.y*66) for p in pts][::-1])
bpy.data.objects.remove(ob,do_unlink=True)

# Kitchen and service line
set_origin(0,160)
box('iron',-355,975,8,1418,65,16)
box('boards',-355,975,58,1430,76,84)
box('wood',-355,975,100,1440,82,6)
box('granite',-355,975,105.5,1450,90,5)
boxes.append([-355,975,54,1450,90,108])
for x in range(-1065,360,88):box('wood',x,935,57,4,5,85)
box('steel',-355,921,24,1428,3,3)
for x in range(-1040,360,120):box('steel',x,929,24,2,18,2)
for x in range(-1000,335,90):
    home('KitchenStool',x,886,0,90)
    boxes.append([x,886,36,36,36,72])
for x in [-842,-219,404]:
    home('KitchenRunStone',x,1337,0,-90)
    boxes.append([x,1337,48,620,66,96])
for x in [-795,-660,-525]:
    home('KitchenHood',x,1335,204,-90,(1.27,1.3,1))
    box('steel',x,1310,218,134.8,81,18)
    for i in range(-60,61,6):box('iron',x+i,1310,208.8,2,69,.5)
    box('steel',x,1330,99,130,72,8)
    for i in range(-60,61,5):box('iron',x+i,1330,104,3,64,2)
for x in [-1095,-952,-215,-55,110,275,445,610]:home('KitchenShelf',x,1357,157,-90)
for x in [-1130,-210,420]:home('KitchenPots',x,1331,95,-90)
for x in [-935,70,540]:home('KitchenThings',x,1331,95,-90)
for x in [-935,-740,-510,-88,281]:
    for j in range(7):
        spin('ceramic',x,991,108+j*1.35,[(0,8),(1.2,12),(1.6,12.2)],14)
for x in [-1000,-630,-335,70,305]:
    menu(x,946,108);drinks(x+30,968,108)
for x in [-835,-280,-218,5]:meal(x,957,108)
# Two-group espresso assembly at the service end
box('iron',155,980,112,92,55,8)
box('steel',155,992,132,88,30,38)
box('steel',155,981,153,95,55,19)
box('iron',155,952,153,88,3,12)
for x in [129,155,181]:
    spin('steel',x,965,135,[(0,5),(4,7),(9,7)])
    box('iron',x+5,955,137,3,19,3,angle=.5)
    for i in [-6,0,6]:box('paint',x+i,950,154,3,1.5,3)
    for y in [974,987,1000]:spin('ceramic',x,y,162.5,[(0,3),(7,4.5)],10)
    spin('ceramic',x,966,116,[(0,3),(7,4.5)],10)
for x in range(115,201,4):box('steel',x,966,116,2,20,.25)
set_origin()
for x in [-2200,-1800,-1400,-960,-480,0,480,960]:
    for y in [370,1125]:
        home('HomePendant',x,y,268)
        spin('lamp',x,y,267,[(0,17),(1.5,18)],16)
for j,x in enumerate([-1020,-660,-300,60,420,780,-1410,-1820,-2220]):
    for i,y in enumerate([220,550]):
        home('KitchenTable',x,y,0,90,(.53,.46,1))
        boxes.append([x,y,38,130,86,76])
        for a in [-1,1]:
            for dx in [-31,31]:
                cy=y+a*rng.uniform(53,64)
                home('KitchenChair',x+dx,cy,0,-90*a+rng.uniform(-7,7))
                boxes.append([x+dx,cy,47,44,44,94])
        menu(x-12,y+4,76)
        if (j+i)%2:drinks(x+46,y+6,76)
        if (j+i)%3==0:meal(x-32,y-20,76)
        if j==3:meal(x+27,y+20,76)
for side in [-1,1]:
    for i,y in enumerate([190,410,630,850,1070,1260]):
        if side<0 and 760<y<1120:continue
        home('HomePictureBay' if i%2==0 else 'HomePictureBoat',(-2424 if side<0 else 1224),y,155,180 if side==1 else 0)
for x in [830,1030]:home('HomePictureBay',x,1532,164,-90)
home('HomeClock',190,1531,263,-90)

# A fitted island on the new flank with a walk-around service gap behind it.
for x,y in [(-1410,1095),(682,1095)]:
    home('KitchenIslandWood' if x<0 else 'KitchenIslandStone',x,y,0)
    boxes.append([x,y,52.5,120,321.2,105])
    home('KitchenThings',x+28,y,105)
    home('KitchenPots',x-24,y-104,105)
    home('KitchenFood',x-24,y+92,105)
for x in [-1410,-1280]:
    home('KitchenShelf',x,1517,159,-90)
for x in [-8,988]:
    home('HomePlant',x+132 if x>0 else -1546,1447,0,0,(.86,.86,.86))
    boxes.append([x+132 if x>0 else -1546,1447,37,44,44,74])
# Preserve all 87 original blockers in their stock order. The new tables follow them.
assert len(boxes)==121
boxes[8][1]+=160
for i in range(9,27):boxes[i][1]+=160
boxes.extend([[-2437,1309.5,195,24,499,390],[-2437,930,328,31,260,126]])
for x in (-2180,-1980,-1780):
    home('KitchenShelf',x,1519,155,-90)
home('KitchenRunWood',-2030,1497,0,-90)
boxes.append([-2030,1497,48,620,66,96])
home('KitchenThings',-2060,1497,95,-90)
home('KitchenFood',-1840,1497,95,-90)
home('KitchenPots',-2258,1497,95,-90)
for x in (-1790,-888,-145,546):
    box('granite',x,789,190,39,39,380)
    box('wood',x,789,47,45,45,94)
    box('green',x,789,97,48,48,8)
    box('green',x,789,348,58,58,12)
    box('wood',x,789,368,73,73,29)
    box('wood',x+74,789,59,132,27,118)
    box('granite',x+80,789,119,135,34,6)
    for dy in (-14,14):
        box('azulejo',x+79,789+dy,64,108,3,87)
    boxes.extend([[x,789,195,46,46,390],[x+82,789,61,131,34,122]])
for y in (789,1460):
    box('wood',-600,y,380,3650,36,20)
    box('green',-600,y,370,3650,41,4)
for x in (-2190,-1915):
    home('KitchenIslandStone',x,1265,0,90,(.85,.56,1))
    boxes.append([x,1265,52.5,180,102,105])
    home('KitchenFood',x,1271,105,-90)
from upper import elevation
elevation()
obj=finish('SM_CafeVilar')
for m in obj.data.materials:
    assert m.name.startswith('CV_')
lights=[[x,y,249,245,3950,425] for x in [-960,-480,0,480,960,-1400,-1800,-2200] for y in [370,1125]]
meta=dict(materials={'CV_'+k:v for k,v in slots.items()},boxes=boxes,lights=lights,triangles=[len(obj.data.loop_triangles)])
assert all((E.parents[1]/'Content'/(path[6:]+'.uasset')).exists() for path in slots.values())
bpy.ops.export_scene.fbx(filepath=str(D/'SM_CafeVilar.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=True,add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',path_mode='STRIP')
bpy.data.orphans_purge(do_recursive=True)
save_site('CafeVilar',meta)
