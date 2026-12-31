"""Parts outside the four body sheets. Radii are in game units, charts in source units."""
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
import police_fleet as g
import police_atlas as atlas
from soup import blob,strip,faces,un,add

g.init(Path.cwd().name.split('-')[0])

def extras(lod):
    x,y,z = g.choose((54,94,107),(63,94,108),(54,92,106))
    u,v = [(16,8),(12,6),(8,4)][lod]
    pod=blob((x,y,z),(11.,11.3,7.2),(2.6,2.4),u,v,.4)
    back=pod[:,:,0].mean(1)<x-7
    low=pod[:,:,2].mean(1)<z-1
    stem=blob((x+3,y-12,z-4),(6.,9.,3.3),(2.5,2.4),u//2,4,.2)
    result=[('Front','Mirror',pod[~back&~low]),('Front','onyx',pod[~back&low]),('Front','aluminium',pod[back]),('Front','onyx',stem)]
    if g.car=='stahl':
        # Follow the measured roof at the feet of the rails along its full length.
        from car import RECT
        x0,y0,step,*_=RECT['top']
        roof=np.load('car/top.npz')['Y']
        bars=blob((-72,49,0),(93,2.4,2.6),(5,3),[28,20,12][lod],6)
        px,py=bars[:,:,0],abs(bars[:,:,1])
        bars[:,:,2]+=nd.map_coordinates(roof,[(py-y0)/step,(px-x0)/step],order=1)+.45
        assert np.isfinite(bars).all()
        result.append(('Body','Bay121820',bars))
    else:
        # The radio fin is on the centre line. The half shell carries its own half.
        from detail import depth
        x=g.choose(0,-105,-110)
        z=depth('top',x,1.)
        fin=blob((x,1.3,z+1),(6.1,1.55,3.8),(2.2,2.2),u,4)
        fin[:,:,0]-=np.maximum(0,fin[:,:,2]-z)*.75
        result.append(('Body','Bay121820',fin))
    return result

def wheel(x,y,lod):
    # Project the two original wheel faces onto separate stepped discs. The tyre,
    # rim lip, brake surface and hub have independent depths and roll as one.
    a=np.linspace(0,np.pi*2,[48,32,20][lod],endpoint=False)
    side=np.sign(y)
    r=g.R
    w=r*.31
    d=np.load(g.dst/'side.npy',mmap_mode='r')
    def ring(frac,offset,profile=False):
        dx,dz=np.cos(a)*frac,np.sin(a)*frac
        depth=np.full_like(a,offset)
        if profile:
            u=(256-x-g.r*dx)*4
            v=(168-g.r-g.r*dz)*4
            measured=nd.map_coordinates(d,[v,u],order=1,mode='nearest')
            depth+=np.clip(measured-(g.outer-4),-5,1.5)*.42
        return np.stack((r*dx,(w*side)+depth*side,r*dz),1)
    result={}
    lip=g.choose(.825,.738,.734)
    tyre=[(lip,-.6),(.91,0),(.98,-1.7),(1.,-3.5),(1.,3.5-2*w),(.94,1.-2*w),(lip,-2*w)]
    if lod==2:tyre=[tyre[i] for i in [0,1,3,4,6]]
    def connect(p,q):
        return strip(p,np.roll(p,-1,0),np.roll(q,-1,0),q,[0,0,0])
    rings=[ring(*q) for q in tyre]
    for p,q in zip(rings,rings[1:]):add(result,'rubber',connect(p,q))
    add(result,'rubber',connect(rings[-1],ring(0,-2*w)))
    rim=[rings[0],ring(lip*.96,0),ring(.68,-1,True),ring(.47,-1.3,True),ring(.24,-.7,True),ring(.14,-.2),ring(0,-.2)]
    if lod==1:rim=[rim[i] for i in [0,1,3,5,6]]
    if lod==2:rim=[rim[i] for i in [0,2,6]]
    for p,q in zip(rim,rim[1:]):add(result,'paint',connect(p,q))
    for label,t in result.items():
        p=t[:,:,:3].reshape(-1,3)*[g.r/r,1,g.r/r]+[x,0,g.r]
        t[:,:,6:]=atlas.uv('side',p).reshape(-1,3,2)
        if label=='rubber':
            k=t[:,:,1].mean(1)*side < w-2
            t[k,:,6:]=atlas.texel(0)
        t[:,:,:3]+=[g.F if x>0 else g.A, y, r]
    return result
