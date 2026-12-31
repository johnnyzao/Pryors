from pathlib import Path
import bpy,sys,numpy as np
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons/MX7'
sys.path.insert(0,str(H))
from shape import warp,normal
bpy.ops.wm.read_factory_settings(use_empty=True)
def read(f):
    bpy.ops.import_scene.fbx(filepath=str(f),axis_forward='-Y',axis_up='Z',use_manual_orientation=True)
    return next(o for o in bpy.context.selected_objects if o.type=='MESH')
if __name__=='__main__':
    o=read(A/'Base/export/SM_MX7_LOD0.fbx')
    print(o.matrix_world,o.dimensions,o.data.vertices[0].co,len(o.data.vertices),len(o.data.polygons))
    d=np.load(A/'Base/levels.npz')
    for l in range(4):print(l,np.unique(d[f'part{l}']),np.unique(d[f'chart{l}'])[:4])
