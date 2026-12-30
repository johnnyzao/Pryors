"""Independent test of exported collision and the visible level buffers, in scaled centimetres."""
import hashlib
import json
from pathlib import Path
import numpy as np
from math import cos,sin,radians

from detail_serra import _payload, SCALE, ORIGIN
import court_routes
import serra_shell

HERE=Path(__file__).resolve().parent
RUN=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())/'output/porto-serradetail-team29'


def solids(boxes):
    corners=[]
    limits=[]
    for part,x,y,z,w,d,h,yaw in boxes:
        c,s=cos(radians(yaw)),sin(radians(yaw))
        corners.append([(x+a*c-b*s,y+a*s+b*c) for a,b in
                        ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))])
        limits.append(((z-h/2)*SCALE,(z+h/2)*SCALE))
    return np.array(corners),np.array(limits)


def triangles(level,trim):
    values=[]
    for group,scale in ((level,SCALE),(trim['Orders'],SCALE),(trim['Belvedere'],1.)):
        for slot,raw in group.items():
            vertices=np.array(raw).reshape(-1,3,8)
            assert np.isfinite(vertices).all()
            xyz=vertices[:,:,:3]
            a,b,c=xyz.transpose(1,0,2)
            norm=np.cross(b-a,c-a)
            area=np.linalg.norm(norm,axis=1)
            assert area.min()>.0001,(slot,area.min())
            assert np.abs((norm/area[:,None])[:,None]-vertices[:,:,3:6]).max()<.003,slot
            values.append(xyz*np.array([1.,1.,scale]))
    return np.concatenate(values)


def corridor(polys,z,segment,radius):
    # Conservative continuous swept prism including square endcaps. Project
    # onto both path axes and every edge normal of the rotated convex faces.
    a,b=np.array(segment)
    lower,upper=np.minimum(a,b)-2*radius,np.maximum(a,b)+2*radius
    keep=((z[:,0]<210)&(z[:,1]>5)&(polys.min(1)<=upper).all(1)&(polys.max(1)>=lower).all(1))
    points=polys[keep]
    if not len(points):
        return []
    along=(b-a)/np.linalg.norm(b-a)
    across=np.array([-along[1],along[0]])
    centre=(a+b)/2
    ex=along*(np.linalg.norm(b-a)/2+radius)
    ey=across*radius
    active=np.ones(len(points),dtype=bool)
    def overlaps(axis):
        v=((points-centre)*axis[:,None]).sum(2)
        w=np.abs(axis@ex)+np.abs(axis@ey)
        return (v.min(1)<=w)&(v.max(1)>=-w)
    for axis in (along,across):
        active &= overlaps(np.tile(axis,(len(points),1)))
    for i in range(points.shape[1]):
        edge=points[:,i]-points[:,i-1]
        active &= overlaps(np.column_stack((-edge[:,1],edge[:,0])))
    return np.where(keep)[0][active]


def ray_tri(a,b,mesh):
    p,q,r=mesh.transpose(1,0,2)
    d=np.array(b)-a
    e,f=q-p,r-p
    h=np.cross(d,f)
    dot=lambda x,y:(x*y).sum(1)
    det=dot(e,h)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-8)
    s=np.array(a)-p
    k=np.cross(s,e)
    u=dot(s,h)*inv
    v=dot(k,d)*inv
    t=dot(k,f)*inv
    return bool(((det!=0)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)&(t>0)&(t<=1)).any())


def ray_box(a,b,boxes):
    for part,x,y,z,w,d,h,yaw in boxes:
        c,s=cos(radians(yaw)),sin(radians(yaw))
        def local(point):
            u,v,t=point
            return np.array([(u-x)*c+(v-y)*s,(v-y)*c-(u-x)*s,t/SCALE-z])
        p=local(a)
        delta=local(b)-p
        enter,exit=0.,1.
        for value,slope,size in zip(p,delta,(w,d,h)):
            if abs(slope)<1e-7:
                if abs(value)>size/2:
                    exit=-1
                continue
            t,u=sorted(((-size/2-value)/slope,(size/2-value)/slope))
            enter=max(enter,t)
            exit=min(exit,u)
        if enter<=exit:
            return True
    return False


def inspect(group,shapes,heights):
    results={}
    for name,points in court_routes.paths():
        for segment in zip(points,points[1:]):
            hits=corridor(shapes,heights,segment,42)
            assert not len(hits),(group,name,segment,len(hits),shapes[hits[0]],heights[hits[0]])
        # 63 cm tests a wider passing envelope. It is not a camera simulation.
        results[name]=all(not len(corridor(shapes,heights,seg,63)) for seg in zip(points,points[1:]))
        assert results[name],(group,name,'63 cm envelope')
    return results


def passing_gap():
    """Prove two independent opposite-direction lanes, at any relative speed.

    On each straight segment x stays between its endpoint values. The gap
    between both x intervals bounds centre separation over the entire crossing.
    """
    paths=dict(court_routes.paths())
    west,east=paths['Fountain-1'],paths['Fountain1']
    assert all(min(p[1] for p in lane)<-1019 and max(p[1] for p in lane)>1031
               for lane in (west,east))
    spacing=min(p[0] for p in east)-max(p[0] for p in west)
    assert spacing>84,spacing
    return spacing-84


def area(boxes,radius):
    """Five-centimetre cell centres inside the ambulatory, excluding all body-height contacts."""
    xs=np.arange(-822.5,825,5)
    x,y=np.meshgrid(xs+court_routes.X,xs)
    free=np.ones_like(y,dtype=bool)
    for _,cx,cy,z,w,d,h,yaw in boxes:
        if (z-h/2)*SCALE>210 or (z+h/2)*SCALE<5:
            continue
        c,s=cos(radians(yaw)),sin(radians(yaw))
        u=np.abs(c*(x-cx)+s*(y-cy))-w/2
        v=np.abs(c*(y-cy)-s*(x-cx))-d/2
        free &= np.maximum(u,0)**2+np.maximum(v,0)**2>radius**2
    return round(float(free.sum()*.0025),2)


def main():
    data=serra_shell.data()
    trim=_payload()
    solids_xy,z=solids(data['boxes'])
    result={'boxes':len(solids_xy),'paths':{},'lines_of_fire':{},'triangles':[]}
    result['opposing_capsule_gap_cm']=passing_gap()
    result['floor_clear_m2']=area(data['boxes'],0)
    result['capsule_centres_m2']=area(data['boxes'],42)
    result['paths']['simple']=inspect('simple',solids_xy,z)
    rays=list(court_routes.shots())
    for name,a,b,blocked in rays:
        assert ray_box(a,b,data['boxes'])==blocked,(name,'box')
    result['lines_of_fire']['simple']=len(rays)
    for lod,level in enumerate(data['levels']):
        mesh=triangles(level,{tag:parts[lod] for tag,parts in trim.items()})
        result['triangles'].append(len(mesh))
        key='LOD'+str(lod)
        coords=mesh[:,:,2]
        keep=(coords.min(1)<210)&(coords.max(1)>5)
        slices=np.column_stack((coords.min(1),coords.max(1)))[keep]
        result['paths'][key]=inspect(key,mesh[keep,:,:2],slices)
        for name,a,b,blocked in rays:
            assert ray_tri(a,b,mesh)==blocked,(name,key,blocked)
        result['lines_of_fire'][key]=len(rays)
        print(key,len(mesh),'triangles. 42 cm swept routes and',len(rays),'rays passed.')
    result.update(deck_world_cm=ORIGIN,structural_height_cm=296*SCALE,room_m=[16.5,16.5],
                  radius_cm=42,larger_envelope_cm=63,unreal_validated=False,
                  sha256={k:hashlib.sha256((HERE/k).read_bytes()).hexdigest() for k in
                          ('SerraCourt.json.gz','SerraDetail.json.gz','SerraDetail.blend')})
    (RUN/'court-checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    main()
