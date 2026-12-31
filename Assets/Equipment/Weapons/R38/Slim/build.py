import bpy,sys,json,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parents[2]/'Assets/Equipment/Weapons/R38'
sys.path.insert(0,str(D))
from shape import warp,normal,assembly
E=D/'export'
E.mkdir(exist_ok=True)
def read(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f),use_manual_orientation=True,axis_forward='-Y',axis_up='Z',use_image_search=False)
    o=bpy.context.selected_objects[0]
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.context.view_layer.objects.active=o
    if len(bpy.context.selected_objects)>1:bpy.ops.object.join()
    return o
def data(m):
    p=np.array([v.co[:] for v in m.vertices])*100
    i=np.array([l.vertex_index for l in m.loops])
    n=np.array([l.vector[:] for l in m.corner_normals])
    return p,i,n,np.array([[l.uv[:] for l in u.data] for u in m.uv_layers])
def cross(p):
    a,b,c=p.reshape(-1,3,3).transpose(1,0,2)
    return np.cross(b-a,c-a)
def size(p):return np.ptp(p,axis=0).round(6).tolist()
if __name__=='__main__':
    report={}
    for folder,pattern in [('Opening','*.fbx'),('Base','*_Fixed*.fbx'),('Levels','*.fbx')]:
        for f in sorted((W/folder/'export').glob(pattern)):
            o=read(f)
            m=o.data
            p,i,n,u=data(m)
            groups=assembly(p,i)
            q=warp(p,groups)
            if f.name=='SM_R38_LOD0.fbx':
                print('SIZE',size(p),p.min(0),p.max(0),flush=True)
                assert abs(size(p)[0]-26.44)<.02
            m.vertices.foreach_set('co',(q*.01).astype('f').ravel())
            m.update()
            m.normals_split_custom_set(normal(n,p[i],groups[1][i]).tolist())
            name=f.name
            if folder!='Levels':name=name.replace('R38_LOD','R38_L0_LOD').replace('R38_Fixed','R38_L0_Fixed')
            o.name=m.name=name[:-4]
            bpy.ops.export_scene.fbx(filepath=str(E/name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
            r,j,h,v=data(read(E/name).data)
            assert np.isfinite(r).all() and np.isfinite(h).all() and len(i)==len(j)
            err=np.abs(q[i]-r[j]).max()
            flipped=int(((cross(p[i])*cross(r[j])).sum(1)<=0).sum())
            bad=int(((h*n).sum(1)<=0).sum())
            uv=float(abs(u-v).max())
            report[name]=dict(triangles=[len(i)//3,len(j)//3],size_cm=[size(p),size(r)],flipped_faces=flipped,flipped_normals=bad,nonfinite=0,max_error_cm=float(err),uv_error=uv)
            assert err<.0001 and not flipped and not bad and uv<.00001,report[name]
    (D/'meshes.json').write_text(json.dumps(report,indent=2))
    with (D/'STATUS.md').open('a',encoding='utf8') as f:f.write('Exportei e reabri os 32 FBX. Confirmei triângulos, normais, UV e dimensões.\n')
