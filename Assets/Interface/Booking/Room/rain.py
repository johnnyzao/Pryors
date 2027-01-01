"""Generate a wrapping tangent slope mask for two independent sheets of glass runoff."""
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
N=512
rng=np.random.default_rng(31277)
height=np.zeros((N,N),'f')
# Keep a dry margin between columns with different speeds.
for lane in range(16):
    for _ in range(rng.integers(2,7)):
        x=lane*32+rng.integers(7,25)
        y=rng.integers(0,N)
        radius=rng.uniform(1.05,2.4)
        length=int(rng.uniform(9,65))
        amp=rng.uniform(.55,1.)
        for k in range(length):
            dx=round(1.22*np.sin(k*.14)+.73*np.sin(k*.22))
            v=amp*(1-k/length)**1.4*.45
            height[(y-k)%N,x+dx]=max(height[(y-k)%N,x+dx],v)
        for i in range(-4,5):
            for j in range(-6,5):
                v=amp*max(0,1-(i/radius)**2-(j/(radius*1.6))**2)**.5
                height[(y+j)%N,x+i]=max(height[(y+j)%N,x+i],v)
h=cv.GaussianBlur(np.pad(height,3,mode='wrap'),(5,5),.79)[3:-3,3:-3]
slope=lambda axis: np.clip((np.roll(h,-1,axis)-np.roll(h,1,axis))*.52+.5,0,1)
packed=np.stack([h,slope(0),slope(1)],axis=-1)
assert cv.imwrite(str(Path(__file__).with_name('T_Runoff.png')),np.rint(packed*255).astype('uint8'))
