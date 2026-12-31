import numpy as np
from shape import HEIGHT,RADIAL,AXES,CENTRES
def validate(r,file,key,v,a,labels):
    def line(name,mask,axis=False):
        q=v[mask];assert len(q),(name,key)
        ends=[]
        for x in (q[:,0].min(),q[:,0].max()):
            m=mask&(abs(v[:,0]-x)<.0002)
            ends.append([(p[m].min(0)+p[m].max(0))/2 for p in (v,a)])
        delta=np.subtract(*ends[::-1]);assert delta[0,0]>1,(name,delta)
        slopes=np.degrees(np.arctan2(delta[:,2],delta[:,0]))
        assert abs(np.diff(slopes)[0])<.05,(name,slopes)
        r.setdefault('slopesDegrees',{})[name]=dict(now=slopes[0],thin=slopes[1],difference=abs(np.diff(slopes)[0]),span=delta[0,0])
    x,y,z=v.T
    if 'L2_' in file:
        line('opticBase',(x>10)&(x<16)&(abs(z-6.5)<.001)&(abs(y)<1.45))
        line('shellCarrier',(labels=='upper')&((abs(x-53.8)<.001)|(abs(x-65.5)<.001)))
        for side in (-1,1):
            m=(labels=='side')&(abs(y-side*1.8)<1.3)&(abs(z+2.17)<1.3)
            assert m.any()
            rad=[np.hypot(p[m,1]-side*1.8*s,p[m,2]+2.17*h) for p,s,h in [(v,1,1),(a,RADIAL,HEIGHT)]]
            assert np.max(abs(rad[1]-RADIAL*rad[0]))<.0001
            r.setdefault('shellHolder',{})[side]=dict(radiusError=float(np.max(abs(rad[1]-RADIAL*rad[0]))),shellToTubeRadialMargin=[1.22-.9,(1.22-.9)*RADIAL])
    elif (labels=='receiver').any():
        for name,part,h in [('receiverTop','receiver',5.65),('receiverBottom','receiver',-1.95),('rail','rail',6.37),('frontSightBase','sight',4.75)]:
            line(name,(labels==part)&(abs(z-h)<.001))
        for name in ('barrel','tube'):line(name,labels==name,True)
        r['engagementCm']={}
        for i,j in [('stock','tang'),('tang','receiver'),('receiver','barrel'),('receiver','tube'),('tube','cap')]:
            overlap=[float(p[labels==i,0].max()-p[labels==j,0].min()) for p in (v,a)]
            r['engagementCm'][i+'_'+j]=overlap
            assert min(overlap)>0
    else:line('pump',(labels=='fore')&(abs(z-3.02)<.001))
    for name in set(labels)&(set(AXES)|set(CENTRES)):
        m=labels==name
        if name in AXES:
            c=AXES[name]
            err=abs(np.hypot(a[m,1],a[m,2]-c*HEIGHT)-RADIAL*np.hypot(y[m],z[m]-c))
        else:
            c=CENTRES[name]
            err=abs((a[m,0]-c)-HEIGHT*(x[m]-c))+abs(a[m,2]-HEIGHT*z[m])
        assert err.max()<.0001
        r.setdefault('roundErrorCm',{})[str(name)]=float(err.max())
