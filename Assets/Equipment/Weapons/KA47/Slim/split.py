"""blender -b Levels/levels.blend -P Slim/split.py : bodies without the charging handle, and the handle."""
import sys,os,bpy,numpy as np
from mathutils import Vector,kdtree
R=os.path.abspath(__file__).replace('\\','/').split('/Assets/')[0]+'/';sys.path.insert(0,R+'Assets/Equipment/Weapons/Pull')
from parts import CHARTS,cut,write
sys.path.insert(0,R+'Assets/Equipment/Weapons/KA47/Slim');import shape,base_parts as D
OUT=R+'Assets/Equipment/Weapons/KA47/Levels/export'
o0=np.load(R+'Assets/Equipment/Weapons/KA47/Base/levels.npz',allow_pickle=True)
for l in range(4):
    own=o0[f'obj{l}']=='body';mv=np.array([str(c).split('/')[0] in CHARTS['KA47'] for c in o0[f'chart{l}'][own]]);P=o0[f'p{l}'][own][mv].copy();pt=o0[f'part{l}'][own][mv]
    for i in np.unique(pt):P[pt==i]=shape.warp(P[pt==i].reshape(-1,3),D.names[i],D.cen[i]).reshape(-1,3,3)
    C=P.mean(1)
    t=kdtree.KDTree(len(C));[t.insert(Vector(c),i) for i,c in enumerate(C)];t.balance()
    for v in('','_L0','_L1','_L2'):
        o=bpy.data.objects[f'SM_KA47{v}_Fixed_LOD{l}'];me=o.data;tk=[];found=set()
        for p in me.polygons:
            c=sum((me.vertices[i].co for i in p.vertices),Vector())/3*100;hit=False
            if len(C):
                _,i,far=t.find(c);hit=me.materials[p.material_index].name=='M_KA47' and far<.006
                if hit:found.add(i)
            tk.append(hit)
        assert len(found)==len(C),(v,l,len(found),len(C))
        write(cut(o,[not x for x in tk],f'o{v}{l}'),OUT,f'SM_KA47{v}_Open_LOD{l}')
        if v=='':
            if any(tk):last=cut(o,tk,f'h{l}')
            write(last,OUT,f'SM_KA47_Handle_LOD{l}')
        print('SPLIT',v,l,len(tk),sum(tk))
