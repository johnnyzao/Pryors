"""High relief for the applied indices and hands. Blender geometry, texture output only."""
import bpy, math, sys
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
d=Path(__file__).resolve().parent
def plate(x,y,sx,sy,rot,z):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z/2))
    o=bpy.context.object
    o.dimensions=(sx,sy,z)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler.z=rot
    b=o.modifiers.new('Rolled rim','BEVEL')
    b.width=.00009
    b.segments=3
plate(0,0,.041,.041,0,.0001)
for i in range(12):
    a=math.radians(30*i)
    plate(.015*math.cos(a),.015*math.sin(a),.0042,.00115 if i!=3 else .0019,a,.0004)
for deg,r,w in [(148,.011,.00105),(34,.015,.00075)]:
    a=math.radians(deg)
    plate(.44*r*math.cos(a),.44*r*math.sin(a),1.12*r,w,a,.00069)
bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=.00145,depth=.0011)
bpy.context.object.location.z=.00055
bpy.ops.wm.save_as_mainfile(filepath=str(d/'Dial.blend'))
