import sys,bpy,runpy,numpy as np
from pathlib import Path
H=Path(__file__).resolve().parent
W=H.parents[2]/'Assets/Equipment/Weapons'
sys.dont_write_bytecode=True
sys.path[:0]=[str(H),str(W/'Pull')]
import parts
original=parts.write
data=np.load(H/'thin.npz');base=np.load(W/'PX9S/Base/levels.npz')
lookup=[{tuple(np.round(a,3)):b for a,b in zip(base[f'p{i}'].reshape(-1,3),data[f'p{i}'].reshape(-1,3)) if a[0]!=b[0]} for i in range(4)]
arrays={}
def mesh(o):
    return np.array([v.co[:] for v in o.data.vertices])*100
def save(o,folder,stem):
    i=int(stem[-1]);p=mesh(o);m=o.data
    t=np.array([v.vertices[:] for v in m.polygons])
    if not i:arrays[stem+'old']=p[t]
    n=np.array([v.vector[:] for v in m.corner_normals]);n[:,0]*=.9
    for v,a in zip(m.vertices,p):
        v.co=lookup[i].get(tuple(np.round(a,3)),a*[1,.9,.9])/100
    m.update();m.normals_split_custom_set((n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-10)).tolist())
    if not i:arrays[stem+'new']=mesh(o)[t]
    original(o,folder,stem)
parts.write=save
for scene,script in [('Base/final','split'),('Levels/levels','split_levels')]:
    bpy.ops.wm.open_mainfile(filepath=str(W/'PX9S'/(scene+'.blend')))
    if script=='split_levels':
        o=bpy.data.objects['SM_PX9S_L2_Piece_LOD0']
        p=mesh(o)[np.array([v.vertices[:] for v in o.data.polygons])]
        arrays['drumold']=p;arrays['drumnew']=p*[1,.9,.9]
    sys.argv=['split','--','PX9S',str(W/'PX9S/Base/levels.npz'),str(H/'export')]
    runpy.run_path(str(W/'Pull'/(script+'.py')))
np.savez(H/'parts.npz',**arrays)
print(len(list((H/'export').glob('*.fbx'))))
