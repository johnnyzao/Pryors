# Generate material data for cylindrical UV coordinates.
import numpy as np, cv2
rng=np.random.default_rng(44)
def bake(name,c,h,r,m):
    v,u=np.gradient(h)
    n=np.stack((-u,v,np.ones_like(u)),2)
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    for k,data in [('Base',c),('Normal',127.5+127.5*n),('ORM',np.stack((np.full_like(r,255),r,m),2))]:
        cv2.imwrite(name+k+'.png',np.clip(data,0,255).astype('uint8')[:,:,::-1])
y,x=np.indices((2048,1024),dtype='f')
a=(x/1023-.5)*np.pi
t=y/2047
s=cv2.imread('Monstro.png')
u=444+np.sin(a)*(322-57*np.clip((.112-t)/.095,0,1))
v=76+1630*t+np.sin(a)**2*(18-32*t)
c=cv2.remap(s,u,v,cv2.INTER_LINEAR)[:,:,::-1].astype('f')
c+=((np.sin(a)**6)*31)[:,:,None]
fade=np.clip((np.abs(a)-1.12)/.40,0,1)[:,:,None]
fade=fade*fade*(3-2*fade)
c=c*(1-fade)+fade*239
l=c.mean(2)
ink=np.clip((115-l)/70,0,1)
silver=np.clip((232-l)/58,0,1)*(1-ink)
grain=rng.normal(size=x.shape).astype('f')
h=cv2.GaussianBlur(silver*1.35+ink*.48,(5,5),.95)+grain*.022
bake('Print',c,h,109-32*silver-19*ink+grain*3,9+149*silver)
g=rng.normal(size=(512,512)).astype('f')
b=cv2.GaussianBlur(g,(31,1),7)*4
bake('Alloy',np.stack([201+b*6,204+b*6,207+b*6],2),b*.052+g*.013,74+b*10+g*3,239+g*2)
