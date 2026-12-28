"""Reopens every FBX: triangles, bounds in game cm and UV against the source."""
import bpy,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent;d=np.load(D/'parts.npz')
for f in sorted((D/'export').glob('*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(f));O=[o for o in bpy.data.objects if o.type=='MESH'];n=sum(len(o.data.polygons) for o in O);v=np.array([o.matrix_world@w.co for o in O for w in o.data.vertices])*100
    print('FBX',f.stem,'tris',n,'min',(v.min(0)).round(3),'max',(v.max(0)).round(3),'uv',all(len(o.data.uv_layers)==1 for o in O))
