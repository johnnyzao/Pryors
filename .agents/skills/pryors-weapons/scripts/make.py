"""blender -b --factory-startup -P make.py -- <weapon folder> <module> [grid]  : builds the four levels, the UV and the .blend"""
import bpy,sys,os,time,numpy as np,importlib,json
a=sys.argv[sys.argv.index('--')+1:];W=os.path.abspath(a[0]);G=int(a[2]) if len(a)>2 else 512
sys.path[:0]=[W,os.path.dirname(os.path.abspath(__file__))]
from kit import Kit
import pack
w=importlib.import_module(a[1]);t=time.time()
ASSETS=getattr(w,'ASSETS',{'':['body','mag'],'_Fixed':['body'],'_Piece':['mag']});OBJ=sorted({o for v in ASSETS.values() for o in v});levels=[];charts=None
for L in range(4):
    k=Kit(L,charts);w.build(k);r=k.finish()
    ch=np.array(r['chart']);U=r['uv'];sg=(U[:,1,0]-U[:,0,0])*(U[:,2,1]-U[:,0,1])-(U[:,1,1]-U[:,0,1])*(U[:,2,0]-U[:,0,0])
    if L==0:   # no mirrored charts: a word painted by a skin must read well on both sides
        charts=k.charts
        for n in charts:charts[n]['flip']=bool(sg[ch==n].sum()<0)
    fl=np.array([charts[n]['flip'] for n in r['chart']]);U[fl,:,0]*=-1
    if L==0:
        for n,c in charts.items():
            q=r['uv'][ch==n]
            if len(q):c['tri']=q;c['lo']=q.reshape(-1,2).min(0);c['hi']=q.reshape(-1,2).max(0)
        for n in [n for n,c in charts.items() if 'tri' not in c]:del charts[n]
    levels.append(r);o=np.array([m[0] for m in r['meta']])[r['part']]
    print(f'LEVEL {L}: {len(r["p"])} tris, { {b:int(sum(o==b)) for b in OBJ} }, open edges {r["open"]}, {time.time()-t:.0f}s',r['p'].reshape(-1,3).min(0).round(2),r['p'].reshape(-1,3).max(0).round(2),flush=True)
if os.environ.get('NOPACK'):place={n:(0,0,0,.01) for n in charts};G=1
else:
    place,s,u=pack.pack(charts,w.ANCHORS,G,pad=1,steps=int(os.environ.get('STEPS',5)),lo=float(os.environ.get('LO',4)),hi=float(os.environ.get('HI',10)));print(f'PACK {s*2048/G:.1f} px/cm at 2048, sheet used {u:.0%}, {len(charts)} charts, {time.time()-t:.0f}s')
for q in(0,3):
    c=np.bincount(levels[q]['part'],minlength=len(levels[q]['names']));print('L',q,[(n,int(x)) for x,n in sorted(zip(c.tolist(),levels[q]['names']),reverse=True)[:45 if q else 12]])
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;out={}
for L,r in enumerate(levels):
    ch=np.array(r['chart']);uv=np.zeros_like(r['uv'])
    for n in set(r['chart']):uv[ch==n]=pack.apply(r['uv'][ch==n],charts[n],place[n],G)
    obj=np.array([m[0] for m in r['meta']])[r['part']];r['uvn']=uv
    for ob in OBJ:
        q=obj==ob;P=r['p'][q].reshape(-1,3);key=np.concatenate([np.round(P*500).astype(np.int64),np.repeat(r['part'][q],3)[:,None]],1);_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1,3)
        ok=(inv[:,0]!=inv[:,1])&(inv[:,1]!=inv[:,2])&(inv[:,0]!=inv[:,2]);m=bpy.data.meshes.new(f'{a[1].upper()}_{ob}_L{L}')
        m.from_pydata((P[ix]/100).tolist(),[],inv[ok].tolist());ul=m.uv_layers.new(name='UVMap');ul.data.foreach_set('uv',uv[q][ok].reshape(-1).astype('f4'))
        m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));bad=m.validate(verbose=False);m.update()
        N=r['n'][q][ok].reshape(-1,3);m.normals_split_custom_set(N.tolist())
        at=m.attributes.new('part','INT','FACE');at.data.foreach_set('value',r['part'][q][ok])
        e=bpy.data.objects.new(m.name,m);sc.collection.objects.link(e);e.hide_render=e.hide_viewport=L>0;print(m.name,len(m.polygons),'validate changed' if bad else 'clean')
    out.update({f'p{L}':r['p'],f'uv{L}':uv,f'n{L}':r['n'],f'part{L}':r['part'],f'obj{L}':obj,f'chart{L}':ch})
_p=levels[0]['p'].reshape(-1,3);json.dump(dict(min=_p.min(0).tolist(),max=_p.max(0).tolist()),open(W+'/box.json','w'));np.savez_compressed(W+'/levels.npz',**out);r=levels[0]
json.dump(dict(assets=ASSETS,names=r['names'],meta=r['meta'],charts={n:dict(zone=c['zone'],mat=c['mat'],w=c['w'],lo=c['lo'].tolist(),hi=c['hi'].tolist(),place=[float(x) for x in place[n]]) for n,c in charts.items()},G=G,chart0=r['chart']),open(W+'/uv.json','w'))
bpy.ops.wm.save_as_mainfile(filepath=W+'/base.blend');print('DONE',round(time.time()-t))
