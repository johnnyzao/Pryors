"""Longitudinal study in local centimetres. The stock and plain tube have independent C2 ramps."""
import numpy as np
from pathlib import Path
import json,sys,hashlib
H=Path(__file__).resolve().parent
E=H/'export_short'
# Start, end, transition length and displacement. The integral of smoothstep
# has unit slope after the blend and exactly zero slope before it.
# The painted grooves occupy drawing X 253..394. Preserve both surrounding
# sections at all four LODs, even the long first segment of the last LOD.
GROOVES=(-30.48,-20.19,.40,.53)
STOCK=(-20.17,-12.43,.68,4.42)
FRONT={'base':(61.08,67.32,.25,5.57),'L0':(61.08,61.66,.10,0.),
       'L1':(60.10,60.71,.025,.58),'L2':(61.08,67.32,.25,1.78)}
def ramp(x,a,b,h):
    def corner(t):
        u=np.clip(t/h,0,1)
        return h*(u**3-.5*u**4)+np.maximum(t-h,0),u*u*(3-2*u)
    p,v=corner(x-a);q,w=corner(x-b+h)
    return (p-q)/(b-a-h),(v-w)/(b-a-h)
def warp(x,level='base'):
    x=np.asarray(x,float);q=x.copy();s=np.ones_like(x)
    for a,b,h,d in (GROOVES,STOCK,FRONT[level]):
        f,g=ramp(x,a,b,h);q-=d*f;s-=d*g
    q+=GROOVES[3]+STOCK[3]
    q=np.where((x>=STOCK[1])&(x<=FRONT[level][0]),x,q)
    return q,s
def read(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f),use_custom_normals=True)
    return sorted(bpy.context.selected_objects,key=lambda o:o.name)
def arrays(o):
    m=o.data
    return np.array([x.co[:] for x in m.vertices])*100,np.array([x.vertex_index for x in m.loops]),np.array([x.vector[:] for x in m.corner_normals]),np.array([[x.uv[:] for x in u.data] for u in m.uv_layers])
def signature(o):
    return [o.name,o.data.name,[u.name for u in o.data.uv_layers],[s.material.name for s in o.material_slots]]
def lengths(p):
    p=p.reshape(-1,3)
    return np.array([-p[:,0].min(),p[:,0].max(),*np.ptp(p,0)]).round(6).tolist()
def faces(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
def hits(t,x):
    a,b,c=t.transpose(1,0,2);b=b-a;c=c-a
    det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
    with np.errstate(all='ignore'):
        u=((x-a[:,0])*c[:,1]+a[:,1]*c[:,0])/det
        v=(-a[:,1]*b[:,0]-(x-a[:,0])*b[:,1])/det
        ok=(u>=0)&(v>=0)&(u+v<=1)
        return (a[:,2]+u*b[:,2]+v*c[:,2])[ok]
def run():
    E.mkdir(exist_ok=True)
    report=dict(columns=['behind_cm','ahead_cm','total_cm','width_cm','height_cm'],files={},minimum_slope={},seat_signed_cm={},protected={},moving='No separate charging handle, bolt, optic or silencer. The removable piece includes the steel lever at L2.')
    for level in FRONT:
        x=np.linspace(-35,80,120001);q,s=warp(x,level)
        assert np.diff(q).min()>0 and s.min()>0
        report['minimum_slope'][level]=float(s.min())
    D=np.load(H/'thin.npz');names=np.array([n.split('/')[0] for n in D['chart0']])
    p=D['p0'];q=p.copy();q[:,:,0]=warp(p[:,:,0])[0]
    np.savez_compressed(H/'short.npz',p0=q)
    report['pin_offsets_cm']={}
    report['front_shift_cm']={k:t[-1] for k,t in FRONT.items()}
    report['groove_row_min_scale']={}
    for l in '0123':
        x=np.unique(D['p'+l][np.char.startswith(D['chart'+l].astype(str),'stock/'),:,0])
        spans=(x[:-1]<(394-870)/22)&(x[1:]>(253-870)/22)
        scale=np.diff(warp(x)[0])/np.diff(x)
        assert scale[spans].min()>=.94
        report['groove_row_min_scale'][l]=float(scale[spans].min())
    for n in np.unique(names):
        a,b=[t[names==n].reshape(-1,3) for t in (p,q)]
        delta=np.ptp(b-a,0).max()
        if n not in ('stock','pipe'):assert delta<1e-6,(n,delta)
        if n.startswith(('socketUpper','socketLower','boss','lidStud','rearPin','archPin','cuffPin','postPin','hinge','bagRear','bagFront')):
            center=(a[:,0].min()+a[:,0].max())/2
            offset=abs(np.mean(b[:,0]-a[:,0])-(warp(center)[0]-center))
            assert offset<.03 and np.array_equal(a,b)
            report['pin_offsets_cm'][n]=float(offset)
        report['protected'][n]=dict(length_cm=[float(np.ptp(t[:,0])) for t in (a,b)],shift_range_cm=float(delta))
    report['width_cm']={n:[float(np.ptp(t[D['obj0']=='mag' if n=='mag' else names==n,:,1])) for t in (p,q)] for n in ['stock','grip','lower','casing','mag']}
    report['palm_cm']=json.load(open(H/'result.json'))['palm_width_cm'][1]
    report['axis_yz_cm']={n:[((t[names==n].reshape(-1,3).min(0)+t[names==n].reshape(-1,3).max(0))[1:]/2).tolist() for t in (p,q)] for n in ['rear','post','pipe','tip','endcap']}
    parts={}
    for f in sorted((H/'export').glob('*.fbx')):
        level=next((k for k in FRONT if '_'+k+'_' in f.name),'base')
        obs=read(f);saved=[];old=[];new=[];errors=[]
        for o in obs:
            m=o.data;p,i,n,u=arrays(o);q=p.copy();q[:,0],s=warp(p[:,0],level)
            # The gas plug ends below the barrel. The sleeve uses the parts atlas.
            if level=='L1':
                gas=(p[:,0]>60.09)&(p[:,0]<61.06)&(p[:,2]<8.05)
                q[gas,0]=p[gas,0];s[gas]=1
            if level=='L2':
                extras=np.zeros(len(p),bool)
                for poly in m.polygons:
                    if 'Parts' in o.material_slots[poly.material_index].name:extras[list(poly.vertices)]=True
                jacket=extras&(p[:,0]>58.9)
                assert jacket.any() or 'Piece' in f.name,signature(o)
                q[jacket,0]=p[jacket,0]-FRONT[level][-1];s[jacket]=1
            v=n.copy();v[:,0]/=s[i];v/=np.linalg.norm(v,axis=1)[:,None]
            co=np.array([x.co[:] for x in m.vertices],dtype='f');co[:,0]=q[:,0]*.01
            m.vertices.foreach_set('co',co.ravel());m.update();m.normals_split_custom_set(v.tolist())
            old.append(p[i].reshape(-1,3,3));new.append(q[i].reshape(-1,3,3))
            saved.append((signature(o),q[i],u,v,n,np.array([x.material_index for x in m.polygons])))
        bpy.ops.export_scene.fbx(filepath=str(E/f.name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
        obs=read(E/f.name);assert len(obs)==len(saved)
        actual=[]
        for o,(sig,q,u,v,n,idx) in zip(obs,saved):
            a,b,c,d=arrays(o);a=a[b];actual.append(a.reshape(-1,3,3))
            assert signature(o)==sig and np.array_equal(idx,[x.material_index for x in o.data.polygons]),(sig,signature(o))
            errors.append([abs(a-q).max(),abs(u-d).max(),(c*v).sum(1).min(),((c*n).sum(1)<=0).sum(),abs(a[:,1:]-q[:,1:]).max()])
        a,b=np.concatenate(old),np.concatenate(actual)
        info=dict(lengths=[lengths(a),lengths(b)],triangles=[len(a),len(b)],flips=int(((faces(a)*faces(b)).sum(1)<=0).sum()),nonfinite=int((~np.isfinite(b)).sum()),names=[v[0] for v in saved],normal_flips=int(sum(e[3] for e in errors)),uv_error=float(max(e[1] for e in errors)),position_error_cm=float(max(e[0] for e in errors)),yz_error_cm=float(max(e[4] for e in errors)),min_normal_dot=float(min(e[2] for e in errors)))
        assert len(a)==len(b) and not any(info[k] for k in ['flips','nonfinite','normal_flips','uv_error','yz_error_cm']) and info['position_error_cm']<.0001 and info['min_normal_dot']>.99,(f,info)
        if 'Piece' in f.name:assert np.array_equal(a,b)
        else:
            assert lengths(b)[1]<=lengths(a)[1]+.00001
            assert abs(lengths(b)[0]-28.48)<.01 and lengths(b)[2]>(98 if level in ('base','L2') else 88)
            assert abs(lengths(a)[1]-lengths(b)[1]-FRONT[level][-1])<.0001
            assert np.array_equal(a[(a[:,:,0]>=-12.4)&(a[:,:,0]<57.15)],b[(a[:,:,0]>=-12.4)&(a[:,:,0]<57.15)])
            info['axis_yz_drift_cm']=info['yz_error_cm']
        if f.stem.endswith('LOD0'):parts[f.stem[:-5]]=(a,b)
        report['files'][f.name]=info
    for level in ['','_L0','_L1','_L2']:
        body=parts['SM_G200'+level+'_Fixed'];mag=parts['SM_G200'+('_L2' if level=='_L2' else '')+'_Piece']
        seat=[[float(hits(t,x).min()-hits(m,x).max()) for x in (16,20,24,28)] for t,m in zip(body,mag)]
        assert np.allclose(*seat);report['seat_signed_cm'][level or 'base']=seat
    for lod in range(4):
        assert np.all(np.diff([report['files'][f'SM_G200_L{i}_LOD{lod}.fbx']['lengths'][1][1] for i in range(3)])>0)
    assert len(report['files'])==40
    (H/'result_short.json').write_text(json.dumps(report,indent=2))
    import runpy
    runpy.run_path(str(H/'verify_short.py'),run_name='__main__')
if __name__=='__main__':
    import bpy
    run()
