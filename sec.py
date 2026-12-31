import bpy,numpy as np
R='C:/Users/guiga/Projects/Pryors/output/brine-1219/'
bpy.ops.wm.open_mainfile(filepath=R+'fit.blend')
o=next(o for o in bpy.context.scene.objects if o.type=='MESH');m=o.data
a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);p=a.reshape(-1,3)
import math
def sec(x,w=.0008):
    s=p[abs(p[:,0]-x)<w];return s
# axis/radius of barrel and tube by free sections
for nm,x,zl,zh in [('barrel',.33,.05,.1),('barrel',.36,.05,.1),('barrel',.10,.06,.1),('barrel',.07,.06,.1),('tube',.33,0,.05),('tube',.36,0,.05),('tube',.07,0,.03),('tube',.1,0,.03)]:
    s=sec(x);s=s[(s[:,2]>zl)&(s[:,2]<zh)]
    A=np.c_[2*s[:,1],2*s[:,2],np.ones(len(s))];b=(s[:,1:]**2).sum(1);c=np.linalg.lstsq(A,b,rcond=None)[0];r=math.sqrt(c[2]+c[0]**2+c[1]**2)
    d=np.hypot(s[:,1]-c[0],s[:,2]-c[1]);print(nm,x,'c',c[:2].round(4),'r',round(r,4),'spread',d.min().round(4),d.max().round(4),len(s))
for x in (.095,.105,.1085,.1095,.1105,.112,.12,.2,.28,.286,.288,.2895,.291,.293,.30,.312):
    s=sec(x);q=s[s[:,2]<.069]
    print(x,len(s),'y',q[:,1].min().round(4),q[:,1].max().round(4),'z',q[:,2].min().round(4),'wallZ',(q[abs(q[:,1])>.02][:,2].max().round(4) if (abs(q[:,1])>.02).any() else None))
# receiver/collar lower front limits ahead of x=.02 near the fore-end's footprint
import json
for x in np.arange(.02,.06,.004):
    s=sec(x);d=np.hypot(s[:,1],s[:,2]-.07);q=s[(s[:,2]<.066)&(abs(s[:,1])>.016)];print(round(float(x),3),'w',len(q),q[:,1].max() if len(q) else None, q[:,2].min() if len(q) else None)
np.save(R+'p.npy',p)
