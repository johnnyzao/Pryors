"""Distant Douro matte, seen only through the individual rain panes."""
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
D=Path(__file__).resolve().parent
r=np.random.default_rng(180)
rand=r.integers
N=1024
y,x=np.mgrid[:N,:N].astype('f')
def clouds(w,h):
    return cv.resize(r.standard_normal((h,w),dtype='f'),(N,N),interpolation=cv.INTER_CUBIC)
def bgr(a):return a[:,:,None]
matte=bgr(159+clouds(5,9)*11+clouds(18,15)*3+y*.055)*np.array([1.13,1.04,.95],dtype='f')
def rect(x,y,w,h,col):
    cv.rectangle(matte,(int(x),int(y)),(int(x+w),int(y+h)),col,-1)
def line(a,b,col,w):
    cv.line(matte,tuple(map(int,a)),tuple(map(int,b)),col,w,cv.LINE_AA)
for j in range(5):
    u=-26
    while u<N:
        w=int(rand(16,54))
        z=int(430+j*40+35*np.sin(u*.007)+rand(-28,21))
        h=int(rand(60,128))
        tint=int(rand(-32,32))
        rect(u,z,w,h,(144+tint,151+tint,158+tint))
        rect(u,z,w,5,(89,98,133))
        rect(u+w-4,z,4,h,(94,99,104))
        for a in range(u+5,u+w-7,10):
            for b in range(z+11,z+h-9,15):
                rect(a,b,5,9,(87,86,83) if rand(8) else (140,192,218))
        u+=w
rect(0,652,N,18,(74,79,80))
iron=(76,74,68)
for h in (413,427,618):
    line((0,h),(1024,h),iron,6)
for i in range(0,1024,23):
    line((i,413),(i+23,427),iron,2)
    line((i,427),(i+23,413),iron,2)
def arch(a):return 438+205*((a-508)/384)**2
for i in range(124,892,12):
    for k in (0,15):line((i,arch(i)+k),(i+12,arch(i+12)+k),iron,5)
    line((i,arch(i)),(i+12,arch(i+12)+15),iron,2)
    if (i-124)%48==0:line((i,427),(i,arch(i)),iron,4)
for i in (97,904):
    rect(i,425,26,244,(90,91,93))
    rect(i-6,600,38,69,(80,81,84))
reflection=matte[315:670][::-1].copy()
matte[670:]=.37*reflection[:354]+np.array([87,79,69],dtype='f')+bgr(clouds(22,450)[670:]*10)
for u,v in [(210,734),(708,802)]:
    line((u,v),(u+148,v),(53,53,53),17)
    rect(u+31,v-24,88,17,(198,196,183))
    rect(u+38,v-22,72,8,(73,76,78))
    line((u+62,v-21),(u+62,v-55),(74,74,71),3)
matte=cv.GaussianBlur(matte,(9,9),2.3)
# Thickness gradients refract the distant bank. Long trails gather on the bottom edge.
water=np.zeros((N,N),'f')
for _ in range(4200):
    a,b=map(int,rand(0,N,2))
    t=int(rand(1,4))
    if rand(12)==0:cv.line(water,(a,b),(a+int(rand(-4,5)),b-int(rand(10,110))),.46,t)
    cv.ellipse(water,(a,b),(t,t+1),0,0,360,1.,-1)
water=cv.GaussianBlur(water,(5,5),1.)
dy,dx=np.gradient(water)
matte=cv.remap(matte,x+dx*35,y+dy*35,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
matte+=bgr((dx+dy)*98+clouds(410,410)*4+clouds(230,4)*5)
assert cv.imwrite(str(D/'T_Quay.png'),np.clip(matte,0,255).astype('uint8'))
