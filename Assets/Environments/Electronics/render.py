import bpy,sys
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
sc=bpy.context.scene
views={
'avenue3D':((-9.5,-44,5.25),(1.2,-12,6.65),28),
'street3D':((1.3,-29.4,1.82),(0,-12.4,3.8),23),
'room3D':((1.35,-10.65,2.14),(-1.25,2.4,1.22),18),
'return':((-.9,9.79,1.91),(.2,-6.39,1.37),19),
'door':((-3.05,-16.305,1.36),(-2.87,-11.66,1.19),27),
'macro':((-3.43,-13.58,1.21),(-3.1,-11.86,.983),48),
'profile':((23.9,-28.72,4.68),(0,-2.7,4.95),24),
'rear':((2.8,33.87,4.52),(0,11.35,4.58),24),
'overhead':((1.32,-8.49,3.41),(-2.48,1.22,1.391),18),
'bench':((-3.65,8.35,1.66),(-5.72,11.8,1.24),25),
'clay':((-9.5,-44,5.25),(1.2,-12,6.65),28)}
sc.render.resolution_percentage=85
sc.cycles.samples=4
sc.render.image_settings.file_format='PNG'
for name in sys.argv[sys.argv.index('--')+1:]:
    pos,to,l=views[name]
    c=sc.camera;c.location=pos;c.rotation_euler=(Vector(to)-Vector(pos)).to_track_quat('-Z','Y').to_euler();c.data.lens=l
    if name=='clay':
        m=bpy.data.materials.new('Control');m.diffuse_color=(.45,.45,.45,1)
        for o in sc.objects:
            if o.type=='MESH' and o.active_material and o.active_material.name!='ES_clear':o.data.materials[0]=m
    sc.render.filepath=str(D/(name+'.png'))
    bpy.ops.render.render(write_still=True)


