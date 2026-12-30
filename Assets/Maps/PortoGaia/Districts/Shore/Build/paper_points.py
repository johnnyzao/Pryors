"""Close actual dry-land outlines at exposed boundary edges for the atlas owner."""
from measure import *
import water_field
t=np.concatenate((v[faces[~outside]],load()))
lines=water_field.crossings(t,WATER)
edges3=np.vstack((t[:,:2,:],t[:,1:,:],t[:,[2,0],:]))
edges3=edges3[(edges3[:,:,2].max(1)>WATER)&(edges3[:,:,2].min(1)<3.)]
a,b=edges3[:,0],edges3[:,1]
# Preserve dry stretches on open boundaries. The water plane need not
# intersect a sloping polygon at the last point on the edge.
p=edges3.copy()
switch=(a[:,0]>b[:,0])|((a[:,0]==b[:,0])&(a[:,1]>b[:,1]))
p[switch]=p[switch,::-1]
u,n=np.unique(p,axis=0,return_counts=True)
boundary=u[n==1]
idx=np.flatnonzero(boundary[:,:,2].min(1)<WATER)
for i in idx:
    a,b=boundary[i]
    end=0 if a[2]<WATER else 1
    boundary[i,end]=a+(b-a)*((WATER-a[2])/(b[2]-a[2]))
all_lines=np.round(np.vstack((lines,boundary[:,:,:2])),5)
all_lines=all_lines[np.linalg.norm(all_lines[:,1]-all_lines[:,0],axis=1)>0]
network=sh.unary_union(sh.linestrings(all_lines))
polys=sorted(sh.get_parts(sh.polygonize(sh.get_parts(network))),key=lambda p:-p.area)
print('polygons',len(polys),[p.area for p in polys[:12]])
assert len(polys)>=2 and polys[1].area>800000
pts=[]
for p in sorted(polys[:2],key=lambda p:p.centroid.y):
    ring=sh.Polygon(p.exterior).simplify(.12)
    assert ring.is_valid and not ring.interiors
    points=np.round(np.array(ring.exterior.coords),4)
    assert np.abs(points[:,0]).max()<782 and np.abs(points[:,1]).max()<1020
    assert sh.Polygon(points).is_valid
    pts.append(points.tolist())
    print('points',len(points),ring.area,ring.bounds)
for name,data in [('banks.json',pts),('paper_ii.json',[[[round(1020+y,4),round(782-x,4)] for x,y in p] for p in pts])]:
    (HERE/name).write_text(json.dumps(data,separators=(',',':'))+'\n')
