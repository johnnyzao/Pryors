"""LB-6 short study. X is measured in cm from the frozen palm pivot."""
from pathlib import Path
import numpy as np
H=Path(__file__).resolve().parent
# Integrate a positive slope with smooth run-in and run-out at each cut.
cuts=[(-36.47,-34.65,.98),(-34.55,-32.99,1.26),(-30.24,-29.31,.64),
      (-28.48,-24.68,2.82),(40.24,46.47,4.03)]
iron=cuts[:-1]+[(40.24,46.47,2.88)]
def panel(x):
    return x*.941+1.74
offsets={69:.72,70:.72,73:1.13,74:1.13,75:1.13}
def skirt(x):
    return .907*x+.8
shells={0:[(-35.6,-2.,5.7)],26:[(-34.55,-12.1,5.7)]}
def warp(x,profile=cuts):
    y=np.array(x,dtype=float)
    for a,b,loss in profile:
        t=np.clip((x-a)/(b-a),0,1)
        w=.12
        u=np.minimum(t,1-t)
        v=np.minimum(u/w,1.)
        s=(w*(v**3-.5*v**4)+np.maximum(u-w,0))/(1-w)
        assert loss<(b-a)*(1-w)
        y=y-loss*(np.where(t<=.5,s,1-s)-float(b<0))
    return y
def transport(p,q,n):
    # Minimal face rotation, preserving the angle of every split normal to its face.
    def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
    a,b=unit(cross(p)),unit(cross(q))
    k=np.cross(a,b)[:,None,:];d=(a*b).sum(1)
    t=np.cross(k,n)
    return unit(n+t+np.cross(k,t)/(1+d[:,None,None]))
def build():
    import array,json
    source=(H/'build.py').read_text()
    exec(source[:source.index('D=dict')]+source[source.index('def box'):source.index('R=dict')],globals())
    E=H/'export_short';E.mkdir(exist_ok=True)
    R=dict(files={},base={},width_cm={},fit={},axes={},cuts=cuts,minimumSlope=min(1-loss/(b-a)/.88 for a,b,loss in cuts),pivot=float(warp(0.)),silencer=None,bolt='No separate moving bolt in the approved mesh',moving='Magazine or coupled magazines')
    def dims(t):
        lo,hi=box(t)
        return dict(behind=-lo[0],ahead=hi[0],total=hi[0]-lo[0],width=hi[1]-lo[1],height=hi[2]-lo[2])
    def fields(root):
        return [(o.id,o.props) for o in walk(root) if o.id in [b'UV',b'UVIndex',b'PolygonVertexIndex',b'Materials',b'Model',b'Geometry',b'Name']]
    R['iron_cuts']=iron
    R['panel']={'slope':.941,'translation_cm':1.74,'stamp_and_vent_loss_pct':5.9}
    R['translations']=offsets
    R['lower_trim_slope']=.907
    def change(p,ids):
        q=p.copy();q[...,0]=warp(p[...,0],iron if '_L0_' in name else cuts)
        for i,profile in shells.items():
            mask=ids==i;q[...,0][mask]=warp(p[...,0][mask],profile)
        mask=np.isin(ids,[1,2])
        q[...,0][mask]=panel(p[...,0][mask])
        mask=np.isin(ids,[3,4])
        q[...,0][mask]=skirt(p[...,0][mask])
        for i,dx in offsets.items():
            mask=ids==i;q[...,0][mask]=p[...,0][mask]+dx
        assert np.allclose(q[...,0][np.isin(ids,[1,2])],panel(p[...,0][np.isin(ids,[1,2])]))
        return q
    def report(p,q,n,m):
        r=check(p,q,n,m);r['lengths_cm']=[dims(p),dims(q)]
        assert np.array_equal(p[...,1:],q[...,1:])
        if 'Piece' not in name:assert r['lengths_cm'][1]['total']>=82
        r['parallel_axis_drift_cm']=float(abs(p[...,1:]-q[...,1:]).max())
        assert np.isfinite(m).all() and not r["flipped"] and not r["normalFlips"] and not r["newInward"],(name,r)
        if any(r[k] for k in ('flipped','normalFlips','newInward','nonfinite')):print('CHECK',name,r,flush=True)
        return r
    D=dict(np.load(H/'thin.npz'));out=D.copy()
    for l in range(4):
        name='LOD'+str(l);p,n,ids,charts=[D[k+str(l)] for k in ('p','n','part','chart')]
        q=change(p,ids);m=transport(p,q,n);r=report(p,q,n,m)
        out['p'+str(l)],out['n'+str(l)]=q,m
        R['base'][l]=r
        rigid={}
        for i in np.unique(ids):
            mask=ids==i;label=charts[mask][0].split('/')[0]
            if i in [11,12,13,14,15,16,17,18,19,20,21,22,23,29,30,31,32,33,34,35,36,37,41,42,76,77] or 45<=i<=75 or 82<=i<=86 or 88<=i<=139:
                diff=q[mask,:,0]-p[mask,:,0]
                rigid[label]=round(float(np.ptp(diff)),8)
        r['rigid_delta_range_cm']=rigid
        if max(rigid.values())>1e-6:print('RIGID',l,{k:v for k,v in rigid.items() if v>1e-6})
        if not l:
            for label,group in dict(grip=[29],stock=[24,25,26,27,28],receiver=range(21),handguard=range(38,76),magazine=[76,77]).items():
                R['width_cm'][label]=[size(t[np.isin(ids,group)])[1] for t in (p,q)]
            for t,label in [(p,'thin'),(q,'short')]:
                lip=box(t[ids==22]);mag=box(t[ids==76]);seat=box(t[ids==21])
                R['fit'][label]=dict(lateral_lip_margin_cm=mag[0,1]-lip[1,1],vertical_overlap_cm=mag[1,2]-seat[0,2],well=seat.tolist(),magazine=mag.tolist())
                R['axes'][label]={charts[ids==i][0].split('/')[0]:box(t[ids==i]).mean(0)[1:].round(5).tolist() for i in (87,90,93,125,133,135)}
    np.savez_compressed(H/'short.npz',**out)
    vertices={}
    for file in sorted((H/'export').glob('*.fbx')):
        l=int(file.stem[-1]);ids=D['part'+str(l)]
        kd=KDTree(len(ids))
        for j,c in enumerate(D['p'+str(l)].mean(1)):kd.insert(c,j)
        kd.balance()
        name=file.name;root,ver=parse_fbx.parse(str(file));before=[];normals=[]
        for z,v,f,N in geometry(root):
            owner=np.full(len(v),-1)
            for j,c in enumerate(v[f].mean(1)):
                _,idx,d=kd.find(c)
                if d<.0001 and (ids[idx] in shells or ids[idx] in offsets or ids[idx] in (1,2,3,4)):owner[f[j]]=ids[idx]
            V=change(v,owner);M=transport(v[f],V[f],N)
            before.append(v[f]);normals.append(N)
            raw=np.array(z['Vertices'].props[0]).reshape(-1,3)
            raw[:,0]=V[:,0]/100
            for key,val in [('Vertices',raw),('Normals',M),('NormalsIndex',np.arange(M.size//3))]:
                a=z[key].props[0];z[key].props[0]=array.array(a.typecode,val.ravel())
        dest=E/name;encode_bin.write(str(dest),encode(root),ver)
        back,_=parse_fbx.parse(str(dest));assert fields(root)==fields(back)
        geos=list(geometry(back))
        P=np.concatenate(before);Q=np.concatenate([v[f] for _,v,f,_ in geos]);vertices[file.stem]=Q
        r=report(P,Q,np.concatenate(normals),np.concatenate([n for _,_,_,n in geos]))
        r['uv_names_topology_materials_equal']=True
        if 'Piece' in name:r['magazine_max_displacement_cm']=float(abs(P-Q).max())
        R['files'][name]=r
    R['shell_profiles']=shells
    R['assemblies']={}
    def rows(t):return np.unique(t.reshape(-1,3).round(6),axis=0)
    for l in range(4):
        for tag in ('','_L0','_L1','_L2'):
            prefix='SM_LB6'+tag;end='_LOD'+str(l)
            fixed=vertices[prefix+'_Fixed'+end];piece=vertices[('SM_LB6_L2' if tag=='_L2' else 'SM_LB6')+'_Piece'+end]
            assert np.array_equal(rows(vertices[prefix+end]),rows(np.vstack([fixed,piece])))
            R['assemblies'][prefix+end]=True
    ref=parse_fbx.parse(str(H.parents[2]/'Assets/Equipment/Weapons/KA47/Levels/export/SM_KA47_LOD0.fbx'))[0]
    R['reference']=dims(np.concatenate([v[f] for _,v,f,_ in geometry(ref)]))
    print(R['base'][0]['lengths_cm'],R['reference'])
    (H/'result_short.json').write_text(json.dumps(R,indent=2))
if __name__=='__main__':build()
