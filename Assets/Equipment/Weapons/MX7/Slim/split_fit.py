"""blender -b Levels/levels.blend -P split_fit.py : bodies without the charging handle, and the handle."""
import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from common import read
sys.dont_write_bytecode=True
from mathutils import Vector,kdtree
sys.path.insert(0,''+Path(__file__).resolve().parents[3].as_posix()+'/Assets/Equipment/Weapons/Pull')
from parts import CHARTS,cut,write
H=''+Path(__file__).resolve().parents[3].as_posix()+'/output/armas-finas/MX7/';OUT=H+'Slim/export';d=np.load(H+'fina.npz')
o0=np.load(''+Path(__file__).resolve().parents[3].as_posix()+'/Assets/Equipment/Weapons/MX7/Base/levels.npz',allow_pickle=True)
Path(OUT).mkdir(parents=True,exist_ok=True)
for l in range(4):
    own=o0[f'obj{l}']=='body';mv=np.array([str(c).split('/')[0] in CHARTS['MX7'] for c in o0[f'chart{l}'][own]]);C=d[f'p{l}'][own].mean(1)[mv]
    t=kdtree.KDTree(len(C));[t.insert(Vector(c),i) for i,c in enumerate(C)];t.balance()
    for v in('','_L0','_L1','_L2'):
        o=read(H+f'export/SM_MX7{v}_Fixed_LOD{l}.fbx');me=o.data;tk=[];found=set()
        for i,m in enumerate(me.materials):
            me.materials[i]=bpy.data.materials[m.name.split('.')[0]]
        for p in me.polygons:
            c=sum((me.vertices[i].co for i in p.vertices),Vector())/3*100;hit=False
            if len(C):
                _,i,far=t.find(c);hit=me.materials[p.material_index].name.split('.')[0]=='M_MX7' and far<.006
                if hit:found.add(i)
            tk.append(hit)
        assert len(found)==len(C),(v,l,len(found),len(C))
        write(cut(o,[not x for x in tk],f'o{v}{l}'),OUT,f'SM_MX7{v}_Open_LOD{l}')
        if v=='':
            if any(tk):last=cut(o,tk,f'h{l}')
            write(last,OUT,f'SM_MX7_Handle_LOD{l}')
        print('SPLIT',v,l,len(tk),sum(tk))
