"""blender -b Levels/levels.blend -P split_fit.py : bodies without the charging handle, and the handle."""
import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))

sys.dont_write_bytecode=True
from mathutils import Vector,kdtree
sys.path.insert(0,''+Path(__file__).resolve().parents[3].as_posix()+'/Assets/Equipment/Weapons/Pull')
from parts import CHARTS,cut,write
H=''+Path(__file__).resolve().parents[3].as_posix()+'/output/armas-finas/VX9/';OUT=H+'Slim/export';d=np.load(H+'thin.npz')
o0=np.load(''+Path(__file__).resolve().parents[3].as_posix()+'/Assets/Equipment/Weapons/VX9/Base/levels.npz',allow_pickle=True)
Path(OUT).mkdir(parents=True,exist_ok=True)
for l in range(4):
    own=o0[f'obj{l}']=='body';mv=np.array([str(c).split('/')[0] in CHARTS['VX9'] for c in o0[f'chart{l}'][own]]);C=d[f'p{l}'][own].mean(1)[mv]
    t=kdtree.KDTree(len(C));[t.insert(Vector(c),i) for i,c in enumerate(C)];t.balance()
    for v in('_L0','_L1','_L2'):
        o=bpy.data.objects[f'SM_VX9{v}_Fixed_LOD{l}'];me=o.data;tk=[];found=set()
        for i,m in enumerate(me.materials):
            me.materials[i]=bpy.data.materials[m.name.split('.')[0]]
        for p in me.polygons:
            c=sum((me.vertices[i].co for i in p.vertices),Vector())/3*100;hit=False
            if len(C):
                _,i,far=t.find(c);hit=me.materials[p.material_index].name.split('.')[0]=='M_VX9' and far<.006
                if hit:found.add(i)
            tk.append(hit)
        assert len(found)==len(C),(v,l,len(found),len(C))
        write(cut(o,[not x for x in tk],f'o{v}{l}'),OUT,f'SM_VX9{v}_Open_LOD{l}')
        print('Split',v,l,len(found))
