"""High-detail rear panel and fluted barrel. Only their heights are used in play."""
from pathlib import Path
import bpy, math, sys
D=Path(__file__).resolve().parent
PROJECT=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def panel(name,width,height,ppm):
    global collection, W,H
    W,H=width,height
    collection=bpy.data.collections.new(name)
    collection['panel']=[width/ppm,height/ppm,width*3]
    S.collection.children.link(collection)
def add(x,y,z,w,h,depth,c=.2,circle=False):
    if circle:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64)
    else:
        bpy.ops.mesh.primitive_cube_add()
    ob=bpy.context.object
    for ch in list(ob.users_collection):ch.objects.unlink(ob)
    collection.objects.link(ob)
    ob.location=((x-W/2)*.001,(H/2-y)*.001,z*.001)
    ob.dimensions=(w*.001,h*.001,depth*.001)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if c:
        b=ob.modifiers.new('Shoulder','BEVEL'); b.width=c*.001;b.segments=3
panel('controls',244,132,1000)
add(122,66,-2,250,138,4,0)
add(94,66,2,154,100,5,2.4)
add(94,66,4,146,92,3,1.3)
add(94,66,5.5,136,82,2,.8)
for x,y in [(186,29),(186,49),(189,103),(214,103)]:
    add(x,y,1,16,16,3,1,True)
    add(x,y,2,13,13,3,1,True)
add(203,73,1.5,43,43,4,1.7,True)
add(203,73,3.8,37,37,2,.9,True)
add(203,73,4.7,17,17,2,.8,True)
add(219,33,1.5,38,34,4,1.6)
panel('focus',496,89,1000)
add(248,44.5,-1,511,100,2,0)
add(248,8,.35,510,16,.8,.36)
add(248,78,.4,510,15,1,.42)
for i in range(-1,97):
    add((i+.5)*496/96,44,1,3.75,35,2.2,.89)
(D/'height').mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'panels.blend'))
sys.argv=['blender','--',str(D/'height')]
height=PROJECT/'.agents/skills/pryors-3d-assets/scripts/height.py'
exec(compile(height.read_text(encoding='utf8'),str(height),'exec'),{'__file__':str(height)})
