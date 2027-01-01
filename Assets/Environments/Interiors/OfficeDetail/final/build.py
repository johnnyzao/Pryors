from pathlib import Path
import bpy,json,sys
D=Path(__file__).parent
scripts=D.parents[3]/'.agents/skills/pryors-decor/scripts'
sys.path.insert(0,str(scripts))
from prop_kit import Kit,AX
spec=dict(id='OfficeDetail',title='OfficeDetail',family='OfficeDetail',sheet='.',atlas=[512,1024],size_cm=[60.9,63.45,45.9],mount='floor',budget=740,content='Interiors',moves={},meshes={'':dict(parts=['Body'],collision=[])},lod_screen=[1,.25,.075])
(D/'prop.json').write_text(json.dumps(spec))
kit=Kit(__file__)
def build(lod):
 M=kit.mesh()
 def box(x,y,z,w,d,h,reg='case',b=0,faces={}):
  lo=[(a-t*.5)/100 for a,t in zip((x,y,z),(w,d,h))]
  hi=[(a+t*.5)/100 for a,t in zip((x,y,z),(w,d,h))]
  uv={}
  for f,(axis,sign) in AX.items():
   a,v=[k for k in range(3) if k!=axis]
   if axis==2:a,v=1,0
   uv[f]=kit.planar(faces.get(f,reg),a,v,lo[a],hi[v],fit=(hi[a]-lo[a],hi[v]-lo[v]))
  kit.box(M,lo,hi,b/100 if lod==0 else 0,uv)
 box(0,0,1.05,16,23,2.1,'case',.43)
 box(2.9,0,12,3,5.6,20.2,'metal',.34)
 box(1.7,0,29,4.6,31,16,'case',.78)
 box(-.8,0,30.5,2.8,52.2,30.8,'case',.36,{'+x':'back'})
 box(-2.245,0,31,.1,49.8,27.8,'glass')
 box(-46,0,.81,14.8,39.3,1.62,'case',.38)
 box(-46,0,1.87,14.1,38.5,.57,'keys',.06)
 box(-46,-27.9,.26,18.9,13.8,.52,'pad',.07)
 box(-46,-27.9,2.02,10.3,6.1,3.04,'case',1.33)
 if lod<2:
  box(-2.23,-21.5,15.92,.1,1.1,.38,'led')
  box(-47,-27.9,3.61,1.9,.65,.31,'metal',.12)
  box(0,0,2.14,14.5,21,.14,'metal')
  box(4.44,0,10.4,.11,3.5,12,'pad')
 if lod==0:
  for i in range(8):box(4.06,(i-3.5)*3,34,.18,2,.38,'pad')
  box(-2.23,0,16.5,.1,49,.11,'metal')
 return {'Body':(M,(0,0,0))}
bpy.context.preferences.filepaths.save_version=0
kit.finish(build)
exec(compile((scripts/'export_prop.py').read_text(encoding='utf-8-sig'),'export_prop.py','exec'),{})
