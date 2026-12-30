"""Generate the outer banks, reusing the city seam in world metres."""
from survey import *
from scipy.optimize import minimize
from scipy.sparse import csr_matrix
from scipy.ndimage import gaussian_filter1d

# Surveyed joins on the two banks. Each end lies below the waterline.
# Shape the larger and smaller beach around the existing Felgueiras pier.
def outline(sign,join):
    east=[(666,250),(689,292),(707,347),(697,389),(670,420),
          (648,460),(645.9,483.8),(653,508),(692,559),
          (729,621),(740,677),(766,759),(754,808),(724,837),
          (649,878),(582,928),(509,955),(432,990),(346,994),
          (251,980),(165,989),(18,1001),(-81,994)] if sign<0 else [
          (674,255),(689,279),(704,337),(732,413),(760,487),
          (768,597),(749,680),(720,753),(678,825),(622,875),
          (517,946),(445,993),(369,1000),(272,992),(208,1002),
          (117,988),(26,996),(-45,988),(-138,999)]
    west=[(-203,993),(-293,979),(-379,999),(-474,986),(-554,955),
          (-633,910),(-702,848),(-738,765),(-765,683),(-760,604),
          (-749,532),(-761,445),(-743,364),(-695,303),
          (-642,259),(-628,245)] if sign<0 else [
          (-224,992),(-335,981),(-439,995),(-539,960),(-604,921),
          (-695,834),(-732,751),(-747,670),(-769,562),(-753,471),
          (-727,394),(-671,319),(-625,272),(-614,246)]
    control=np.array([join[0,:2],*east,*west,join[-1,:2]])
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(control,axis=0),axis=1))]
    a=np.linspace(0,d[-1],1+int(d[-1]/4))
    curve=CubicSpline(d,control,bc_type='natural')(a)
    tang=np.gradient(curve,axis=0)
    out=tang[:,[1,0]]*[1,-1]
    out/=np.linalg.norm(out,axis=1)[:,None]
    length=np.minimum(a,a[-1]-a)
    wave=1.1*np.sin(a/19)+.68*np.sin(a/8)+.53*np.sin(a/5)
    calm=np.clip((length-8)/42,0,1)
    if sign<0:
        calm*=np.clip((np.linalg.norm(curve-[646,484],axis=1)-12)/40,0,1)
    shore=curve+out*(wave*calm)[:,None]
    return shore,out,np.clip(length/50,0,1)

def crest(join):
    sel=np.flatnonzero(join[:,1]>232)
    p=join[sel[0]:sel[-1]+1]
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    s=np.arange(0,d[-1],6.)
    x=np.stack([np.interp(s,d,j) for j in p.T],axis=1)
    e=np.gradient(gaussian_filter1d(x[:,:2],4,axis=0),axis=0)
    e=e[:,[1,0]]*[1,-1]
    e/=np.linalg.norm(e,axis=1)[:,None]
    return x,e

def soften(points,f,z,locked,sign,join):
    """Spread concentrated rises over usable land without moving stops or water."""
    t=points[f]
    d=np.roll(t,1,axis=1)-np.roll(t,-1,axis=1)
    area=abs(np.sum(t[:,:,0]*d[:,:,1],axis=1))
    ids=np.arange(len(t)).repeat(3)
    gx,gy=(csr_matrix(((axis/area[:,None]).ravel(),(ids,f.ravel())),
                     shape=(len(t),len(z))) for axis in d.transpose(2,0,1))
    tx,ty=gx.T.tocsr(),gy.T.tocsr()
    initial=z.copy()
    # Penalise excess face grade. A fourth-power loss protects the worst
    # triangles at the fixed 37 m cliff-to-pier join in preference to the mean.
    area/=area.mean()
    threshold,scale,regular=.22,350,.0025
    def loss(a):
        x,y=gx@a,gy@a
        mag=np.hypot(x,y)
        err=np.maximum(0,mag-threshold)
        cost=area*(err**2+scale*err**4)
        grad=area*(2*err+4*scale*err**3)/np.maximum(mag,1e-8)
        delta=a-initial
        dz=tx@(grad*x)+ty@(grad*y)+2*regular*delta
        dz[locked]=0
        return cost.sum()+regular*np.sum(delta*delta),dz
    result=minimize(loss,z,method='L-BFGS-B',jac=True,
                    options={'maxiter':250,'maxcor':7,'ftol':1e-11})
    initial=result.x
    if sign<0:
        # Keep the first section at Mouzinho clear of the pier's tight inland turn.
        d=np.linalg.norm(points-[565,445],axis=1)
        p=sh.LineString(join[:,:2])
        near=np.flatnonzero((d<124)&(~locked))
        along=sh.line_locate_point(p,sh.points(points[near]))
        distance=sh.distance(p,sh.points(points[near]))
        ridge=np.interp(along,np.r_[0,np.cumsum(np.linalg.norm(np.diff(join[:,:2],axis=0),axis=1))],join[:,2])
        grade=.07+.17*np.clip((d[near]-55)/60,0,1)
        # A soft constraint against the radial descent. The fixed contacts on
        # either side are too close to make every face level.
        u=np.minimum(distance,10)
        h=ridge-grade*u-.71*np.maximum(0,distance-u)
        amount=np.clip((124-d[near])/36,0,1)
        initial[near]+=amount*np.maximum(0,h-initial[near])*(~locked[near])
        locked[near[(distance<9)&(d[near]<82)]]=True
    threshold,scale,regular=.743,10,.00001
    return minimize(loss,initial,method='L-BFGS-B',jac=True,
                    options={'maxiter':160,'ftol':1e-12}).x

def bank_mesh(sign):
    join=chain(sign)
    shore,out,w=outline(sign,join)
    # End the bank below swimming depth and provide a shallow underwater runout.
    end=shore+out*(21*w)[:,None]
    poly=sh.Polygon(np.vstack((join[:,:2],end[-2:0:-1])))
    assert poly.is_valid,sh.is_valid_reason(poly)
    sh.prepare(poly)
    inside=sh.LineString(join[:,:2])
    outside=sh.LineString(end)
    side=sh.LineString(shore)
    controls=[join[::4]]
    # A thin plate interpolant favours continuous changes of grade.
    top,e=crest(join)
    offset=np.clip((top[:,2]-3)*.65,4,21)
    controls=[top, np.column_stack((top[:,:2]+(offset[:,None]*e),top[:,2]-.052*offset))]
    controls+=[join[join[:,1]<232]]
    ids=np.arange(3,len(shore)-3,4)
    for dist,z in [(0,WATER),(-15,1.32),(21,-2.85)]:
        points=shore+out*(dist*w)[:,None]
        valid=ids[(w[ids]>.16) & (sh.distance(inside,sh.points(points[ids]))>8)]
        controls.append(np.column_stack((points[valid],np.full(len(valid),z))))
    if sign<0:
        axis=np.array([math.cos(450/700),math.sin(450/700)])
        lateral=axis[::-1]*[1,-1]
        controls.append(np.array([(*((axis*r)+(lateral*y)),z) for r,z in
                       [(783,1.66),(784,1.55),(786,1.32),(790,.92),(795,.45),(800,.22)]
                       for y in (-2,0,2)]))
    controls=np.vstack(controls)
    _,idx=np.unique(controls[:,:2],axis=0,return_index=True)
    controls=controls[np.sort(idx)]
    height=RBFInterpolator(controls[:,:2],controls[:,2],smoothing=1.5)
    # Delaunay fill with exact unmodified seam edges and metre-scale contacts.
    x,y=np.meshgrid(np.arange(-783,785,7.5),np.arange(231,1035,6.5))
    x[1::2]+=3.75
    grid=np.stack((x.ravel(),y.ravel()),1)
    grid=grid[sh.contains_xy(poly,*grid.T)]
    grid=grid[(sh.distance(inside,sh.points(grid))>2.65)&(sh.distance(outside,sh.points(grid))>2.8)]
    nodes=shore[w>.12]
    nw=len(nodes)
    if sign<0:
        path_axis=np.array([math.cos(470/700),math.sin(470/700)])
        path_at=np.arange(732,817,5)
        path_z=np.interp(path_at,[732,772,792,812],[38.95,17.15,7.65,3.55])
        nodes=np.vstack((nodes,controls[-18:,:2],path_at[:,None]*path_axis))
    grid=grid[cKDTree(nodes).query(grid)[0]>2.5]
    points=np.vstack((join[:,:2],end[-2:0:-1],nodes,grid))
    t=Delaunay(points)
    f=t.simplices
    f=f[sh.contains_xy(poly,*points[f].mean(axis=1).T)]
    boundary=np.arange(len(join)+len(end)-2)
    a=np.minimum(boundary,np.roll(boundary,-1))*1000000+np.maximum(boundary,np.roll(boundary,-1))
    b,c=np.unique(edges(f),return_counts=True)
    missing=np.setdiff1d(a,b[c==1])
    if len(missing):
        print('missing',len(missing),unpack(missing)[:20])
        for p,q in unpack(missing)[:5]:print(p,q,points[p],points[q])
        raise ValueError('rim edge')
    z=height(points)
    z[:len(join)]=join[:,2]
    start=len(join)+len(end)-2
    z[len(join):start]=np.minimum(-1.9,z[len(join):start])
    z[start:start+nw]=WATER
    locked=(np.arange(len(z))<start+nw) | (z<WATER)
    if sign<0:
        locked[start+nw:start+nw+18]=True
        z[start+nw:start+nw+18]=controls[-18:,2]
        m=start+nw+18
        z[m:m+len(path_z)]=path_z
        locked[m:m+len(path_z)]=True
    z=soften(points,f,z,locked,sign,join)
    xyz=np.column_stack((points,z))
    xyz[:,1]*=sign
    if sign>0: f=f[:,::-1]
    return xyz,f,shore*[1,sign]

if __name__=='__main__':
    for sign in (-1,1):
        p,f,s=bank_mesh(sign)
        t=p[f]
        print(sign,p.shape,f.shape,p.min(0),p.max(0))
        stats(t,True,True)
        d=sh.distance(sh.LineString(chain(sign)[:,:2]),sh.points(t.mean(1)[:,:2]*[1,sign]))
        stats(t,d<20,True)
        np.savez(HERE/('bank%d'%sign),p=p,f=f,s=s)
