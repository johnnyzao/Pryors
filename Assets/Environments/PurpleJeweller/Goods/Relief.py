"""Engraved dial, gold hands and sewn leather relief, baked independently of the runtime geometry."""
import sys
import math
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root/'.agents/skills/pryors-3d-assets/scripts'))
import relief as r

r.start()
r.panel('Dial', .048, .048, 256)
r.base()
for i in range(60):
    thick = i%5 == 0
    size = .0054 if thick else .0012
    width = .00055 if thick else .00015
    a = i * math.pi/30
    r.box(-width, width, .0223-size, .0223, -.00002, .00035 if thick else .00015, .00008)
    r.now.objects[-1].rotation_euler.z = a
for angle, length, width, z in ((60,.012,.0009,.00045), (-60,.0175,.00063,.0008)):
    r.box(-width,width,-.0015,length,0,z,.00012)
    r.now.objects[-1].rotation_euler.z=math.radians(angle)
r.disc(0,0,.00185,0,.001,24,dome=.0002)
r.panel('Strap',.028,.105,128)
r.base()
r.sweep([(-.014,0),(-.012,.0006),(-.011,.0006),(-.010,.00027),(-.009,.0005),(-.006,.001),(.006,.001),(.009,.0005),(.010,.00027),(.011,.0006),(.012,.0006),(.014,0)],-.055,.055)
for x in (-.010,.010):
    for i in range(21):
        a = -.0525 + .005*i
        r.box(x-.00055,x+.00055,a+.0007,a+.0043,0,.00090,.00042)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'output/PurpleJeweller/Goods/Detail.blend'))
