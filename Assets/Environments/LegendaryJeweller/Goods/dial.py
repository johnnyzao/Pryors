"""High relief watch face in metres, for the neutral height bake only."""
import bpy
import math
from pathlib import Path

bpy.ops.wm.read_factory_settings(use_empty=True)
out = Path(__file__).resolve().parent
bpy.context.preferences.filepaths.save_version = 0


def disc(x, y, z, radius):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=radius*.001, depth=.00008,
                                       location=(x*.001, y*.001, (z-.04)*.001))


def bar(angle, length, width, distance, height, offset=0, lateral=0):
    a = math.radians(angle)
    x = distance*math.sin(a)+lateral*math.cos(a)
    y = distance*math.cos(a)-lateral*math.sin(a)+offset
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x*.001, y*.001, height*.0005))
    ob = bpy.context.object
    ob.dimensions = (width*.001, length*.001, height*.001)
    ob.rotation_euler.z = -a


disc(0, 0, 0, 34)
for i in range(60):
    bar(i*6, .76 if i%5==0 else .44, .12, 19.15, .035)
    if i%5==0:
        for shift in ([-.51, .51] if not i else [0]):
            bar(i*6, 3.75 if i!=30 else 1.65, .71, 16.9 if i!=30 else 17.65, .28, lateral=shift)
disc(0, -9.8, .065, 6)
disc(0, -9.8, .034, 5.78)
for i in range(12):
    bar(i*30, 1, .14, 5.1, .138, -9.8)
bar(355, 4.65, .183, 1.84, .205, -9.8)
disc(0, -9.8, .29, .41)
bar(296, 12.8, .97, 5.4, .45)
bar(44, 17.2, .62, 7.35, .63)
disc(0, 0, .74, 1.12)
disc(0, 0, .85, .43)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Dial.blend'))
