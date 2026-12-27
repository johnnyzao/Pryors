import bpy as b, sys, os
from mathutils import Vector
from pathlib import Path
B=Path(__file__).parent.resolve()
S=b.context.scene
S.render.engine='CYCLES'
S.cycles.samples=12
S.cycles.use_denoising=True
S.cycles.transparent_max_bounces=12
S.render.resolution_percentage=100
S.view_settings.view_transform='AgX'
S.world.color=(.56,.56,.56)
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for p,power,w in [((3,4,8),680,5),((-3,-3,6),900,4),((4,-6,3),200,3)]:
    b.ops.object.light_add(type='AREA',location=p)
    l=b.context.object
    l.data.energy=power
    l.data.shape='DISK'
    l.data.size=w
    aim(l,(0,0,1.3))
b.ops.object.camera_add()
cam=S.camera=b.context.object
cam.data.type='ORTHO'
views={'side':((0,20,0),(-1.3,0,1.65),10.4,1344,482),'front':((20,0,0),(0,0,1.7),4,680,680),'rear':((-20,0,0),(0,0,1.7),4,680,680),'angle':((11,16,5),(-1,0,1.7),10.6,1440,740),'top':((0,0,20),(-1,0,1.65),11,1056,900),'detail':((6,12,1),(.85,0,1.52),3.7,1000,800)}
for name in sys.argv[sys.argv.index('--')+1:]:
    p,t,w,x,y=views[name]
    cam.location=Vector(t)+Vector(p)
    aim(cam,t)
    cam.data.ortho_scale=w
    S.render.resolution_x=x
    S.render.resolution_y=y
    S.render.filepath=str(B/(name+'.png'))
    b.ops.render.render(write_still=True)
