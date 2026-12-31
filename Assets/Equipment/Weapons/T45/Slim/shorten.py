import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(H))
bpy.ops.wm.open_mainfile(filepath=str(H/'study.blend'),load_ui=False)
s=bpy.context.scene
def points(o):return np.array([v.co[:] for v in o.data.vertices])*100
def leather(o):
    p=points(o)
    ix=[i for f in o.data.polygons if f.material_index==1 for i in f.vertices]
    return p[ix][p[ix,0]<0]
for i in range(4):
    a=leather(s.objects[f'SM_T45_L1_LOD{i}'])
    print('LEATHER',i,a[:,0].min(),a[:,0].max())
if sys.argv[-1]!='probe':
    from length import run
    run(H,s,sys.argv[-1])
