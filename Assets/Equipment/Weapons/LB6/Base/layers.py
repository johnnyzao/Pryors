"""Convert the real Blender mesh bake to the weapon kit and combine VTD contact masks."""
from pathlib import Path
import numpy as np, cv2, sys, json, os
w=Path(__file__).resolve().parent
sys.path.insert(0,str(sys.argv[1]))
import layer_composite as lc
m=w/'maps'
b=w/'bake'
b.mkdir(exist_ok=True)
recipe={'size':2048,'maps':'maps','wear':'medium','physical_scale':True,'microsurface':False,
        'layers':[
            {'name':'Ground','fill':{'basecolor':[.50,.50,.50],'roughness':.50,'metallic':0,'height':.5}},
            {'name':'Convex polish','fill':{'basecolor':[.67,.67,.67],'roughness':.36,'metallic':0,'height':.5},
             'mask':{'source':'map:curvature','levels':[.535,.78]}},
            {'name':'Creases','fill':{'basecolor':[.37,.37,.37],'roughness':.71,'metallic':0,'height':.5},
             'mask':{'source':'map:ambient_occlusion','levels':[.76,.29]}}
        ]}
(w/'recipe.json').write_text(json.dumps(recipe,indent=2))
work=b/'vtd'
work.mkdir(exist_ok=True)
ctx,story=lc.build_context(recipe,w,work,2048)
mix,report=lc.composite_layers(recipe['layers'],ctx,w,work,2048,None,story)
print(report)
def save(name,array):
    np.save(b/(name+'.npy'),array[::-1].astype(np.float16))
def load(name):
    a=cv2.imread(str(m/(name+'.png')),cv2.IMREAD_UNCHANGED)
    if a.ndim==2:a=np.repeat(a[...,None],3,axis=-1)
    return a[:,:,:3][:,:,::-1].astype('f4')/np.iinfo(a.dtype).max
save('normal',load('bevel_normal'))
ao=load('ambient_occlusion')
save('ao',ao)
pts=load('curvature')
pts[...,0]=mix['roughness']
pts[...,1]=0
save('data',pts)
save('colour',mix['basecolor'])
np.save(b/'hit.npy',(load('world_space_normals').max(-1)[::-1]>.005).astype('u1'))
for key in ['normal','ao','data','colour','hit']:
    a=np.load(b/(key+'.npy'))
    print(key,a.shape,np.percentile(a,[2,50,98]))
