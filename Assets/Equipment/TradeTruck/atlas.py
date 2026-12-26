"""Pack the project's reusable Dock 07 surfaces for one draw call."""
from pathlib import Path
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent
D=H.parents[1]/'Shared/Materials/Dock07'
# coating, tint, roughness, metallic, self illumination
palette=[
('navy','232528',91,35,0),('rubber','19191b',167,0,0),('steel','a39a91',83,156,0),('steel','544f4d',112,123,0),
('glass','344354',38,104,0),('lamp','101114',126,15,0),('navy','158969',86,38,0),('steel','ba853d',78,141,0),
('light','ffad34',71,18,.53),('light','ffdf9a',69,9,1),('light','ad2418',70,14,.18),('lamp','524031',142,26,0),
('steel','7b6650',92,89,0),('lamp','dad3b9',180,0,0),('navy','363a3e',105,35,0),('light','b7daca',65,3,.27)]
N=512
out={k:np.zeros((4*N,4*N,3),dtype=np.uint8) for k in ('BaseColor','Normal','ORM','Emission')}
rng=np.random.default_rng(5911)
for i,(kind,hexcode,r,m,e) in enumerate(palette):
    def read(channel):
        f=D/kind/f'{kind}_{channel}.png'
        return np.asarray(Image.open(f).convert('RGB').resize((N,N)),dtype='f')
    tint=np.array(list(bytes.fromhex(hexcode)))
    base=read('basecolor').mean(2)
    variation=(base-base.mean())/max(1,base.std())
    y,x=np.mgrid[0:N,0:N]/N
    grain=rng.normal(size=base.shape)
    streak=rng.normal(size=(N,1))
    v=variation*2.7+grain*.95
    if kind=='steel': v+=streak*3
    if i==4: v=30*(.5-y)+5*np.sin(x*5+y*3)+grain*.3
    if kind=='light': v+=4*np.sin(x*220)+3*np.sin(y*230)
    colour=tint+v[:,:,None]
    rough=r+variation*7+grain*3
    normal=read('normal')
    strength=.18 if i==4 else .8
    normal[:,:,:2]=127.5+(normal[:,:,:2]-127.5)*strength+grain[:,:,None]*1.3
    normal[:,:,2]=127.5+np.sqrt(np.clip(127.5**2-((normal[:,:,:2]-127.5)**2).sum(2),0,None))
    orm=np.stack((read('orm')[:,:,0],rough,m+grain),axis=2)
    a,b=divmod(i,4)
    for k,data in zip(out,(colour,normal,orm,colour*e)):
        out[k][a*N:a*N+N,b*N:b*N+N]=data.clip(0,255).astype('uint8')
out['NormalDX']=out['Normal'].copy()
out['NormalDX'][:,:,1]=255-out['NormalDX'][:,:,1]
for k,data in out.items(): Image.fromarray(data).save(H/f'T_TradeTruck_{k}.png')
