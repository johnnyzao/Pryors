"""Assemble the isolated ground and collision data, without opening Unreal."""
from measure import *
from porto_ground_cuts import apply
import water_field
import cv2

def snap(g,items,is_plant):
    # Reuse the same source instances, crevices, orientations, sizes and
    # planting order. Move along their existing polar ray to the matching contour.
    r=np.asarray(items)
    axis=r[:,:2]/np.linalg.norm(r[:,:2],axis=1)[:,None]
    rr=np.arange(588.,1300.,1.5)
    z=g.floor((axis[:,None,:]*rr[None,:,None]).reshape(-1,2)).reshape(len(r),-1)
    target=r[:,2]+(.18 if is_plant else 0)
    cost=abs(z-target[:,None])
    best=np.nanargmin(cost,axis=1)
    result=[]
    for i,j in enumerate(best):
        pos=axis[i]*rr[j]
        actual=g.floor(np.array([pos]))[0]
        result.append([*pos,actual-(.18 if is_plant else 0),*r[i,3:]])
    return result

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_atlas(ground):
    # Both red and blue select this revision because a rehearsal can load either
    # bank package. The independent southern city retains its own green channel.
    lines=water_field.crossings(ground,WATER)
    assert np.abs(lines).max()<1018
    mask=np.ones((4096,4096),'u1')
    px=water_field.pixels
    cv2.polylines(mask,list(px(lines)),False,0)
    for outline in water_field.piers(D):
        cv2.polylines(mask,[px(outline)],True,0)
    coast=water_field.proximity(mask)
    green=cv2.imread(str(SRC/'T_Shore.png'))[:,:,1]
    atlas=cv2.merge((coast,green,coast))
    assert cv2.imwrite(str(HERE/'T_ShoreRim.png'),atlas)
    assert np.array_equal(cv2.imread(str(HERE/'T_ShoreRim.png')),atlas)

def main():
    t=load()
    g=Ground(t)
    plants=snap(g,shrubs,True)
    shelf=snap(g,rocks,False)
    reef=np.array(list(pc.ledges(shelf,read('ledges.json')))).reshape(-1,3,3)
    # Retain exact old face numbers for the five parcel cuts.
    layer=np.frombuffer(layers,'u1').copy()
    layer[outside]=3
    pt,ids,mats,finish=apply(v.tolist(),ter['indices'],layer.tobytes(),bytes(slots))
    kept=np.frombuffer(mats,'u1')==0
    original=np.array(pt)[np.asarray(ids).reshape(-1,3)[kept]]
    base=np.frombuffer(finish,'u1')[kept]
    mid=t.mean(1)
    station=700*np.arctan2(-mid[:,1],mid[:,0])
    beach=(station>265)&(station<1048)&(mid[:,0]>0)&(mid[:,1]<-215)
    batches=[np.concatenate((original[base==i],x)) for i,x in enumerate(
              [t[:0],t[~beach],t[beach],reef])]
    assert sum(map(len,batches))==len(original)+len(t)+len(reef)
    from pavement import sort_footways
    batches=sort_footways(batches,read('layout.json')['buildings'])
    dry=np.flatnonzero((mid[:,2]>1)&(mid[:,2]<43)&(abs(mid[:,0])>80)&(abs(mid[:,1])>270))
    probes=mid[dry[::max(1,len(dry)//96)]]
    x,y,z=probes.T
    assert np.allclose(g.floor(probes[:,:2]),z)
    points=np.vstack([b.reshape(-1,3) for b in batches])
    assert np.isfinite(points).all()
    # Float32 centimetres are the same as the final Unreal position buffer.
    buf=(points*100).astype('<f4').tobytes()
    paths=[SRC/name for name in ('layout.json','terrain.json','surfaces.bin','streets.bin','cover.bin','installations.json','ledges.json')]
    paths+=[ROOT/'Tools'/name for name in ('porto_coast.py','porto_ground_cuts.py','porto_n1_fit.py','porto_t1_fit.py')]
    paths+=[ROOT/'Assets/Environments'/name/'ground.json' for name in ('Pharmacy/F1','PortoC1','PortoC2')]
    meta=dict(inputs={p.relative_to(ROOT).as_posix():digest(p) for p in paths},
              batches=[len(b) for b in batches],old_ground=len(original)+len(reef)+int(outside.sum()),
              old_plants=shrubs,plants=plants,probes=probes.tolist(),sha256=hashlib.sha256(buf).hexdigest())
    data=json.dumps(meta,separators=(',',':'),allow_nan=False).encode()+b'\n'+buf
    (HERE/'coast_rim.bin.gz').write_bytes(gzip.compress(data,compresslevel=5,mtime=0))
    print('Packed',meta['batches'],meta['old_ground'],len(plants),len(probes),meta['sha256'])
    outline=water_field.crossings(np.concatenate((original,t)),WATER)
    (HERE/'shorelines.json').write_text(json.dumps(outline.round(4).tolist(),separators=(',',':')),encoding='utf8')
    write_atlas(np.vstack(batches))
    print('Shore',len(outline),outline.min((0,1)),outline.max((0,1)))
if __name__=='__main__':
    main()
