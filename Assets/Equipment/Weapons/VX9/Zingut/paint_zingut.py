import sys, cv2, numpy as np
from pathlib import Path
source = Path(__file__).parent
sys.path.insert(0, str(source.parents[3] / '.agents/skills/pryors-weapons/scripts'))
import sheet
from textures import ZONES,noise,ss,bleed
S=2048
s=sheet.read('VX9',S)
def rd(n):return cv2.imread('VX9/textures/T_VX9_'+n+'.png')[::-1,:,::-1]
base,orm,mask=[rd(n).astype('f4')/255 for n in ('BaseColor','ORM','Mask')]
zones=rd('Zones')
p=s['pos'];x,y,h=p.transpose(2,0,1);valid=s['id']>=0
parts=np.array([v.split('/')[0] for v in s['names']]+[''])[s['id']]
q=valid&np.logical_or.reduce([(zones==ZONES[k]).all(-1) for k in ('stock','body','grip','handguard','suppressor')])&np.isin(parts,['frame','tube','strut','web','brace','grip','upperL','upperR','bumpL','bumpR','lower','hgL','hgR','can','stripL','stripR','lip','neck','sill','brow','stop','guard','ear','yoke','clamp'])
q&=~((parts=='lower')&(y<0)&(x>13.35)&(x<16.2)&(h>7.23)&(h<8.67))
q|=valid&(parts=='can')&(x>49.11)&(x<57.49)
ink=base.copy()
for side in ('left','right'):
 art=cv2.imread(str(source / (side+'.png')))[:,:,::-1].astype('f4')/255
 hit=q&((y<0) if side=='left' else (y>=0))
 sample=cv2.remap(art,(25+x)*60,(18-h)*60,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
 ink[hit]=sample[hit]
wear=ss(.07,.52,mask[...,0]);dirt=mask[...,1]
grain=noise(p[q],.36,8)
chip=ss(1.91,2.65,grain+mask[...,0][q]*3+noise(p[q],2,5)*.24)
mix=np.maximum(wear[q],chip)
value=(.80+.055*grain+.055*noise(p[q],3.2,12))*(1-.46*dirt[q])
ink[q]=ink[q]*value[:,None]*(1-mix[:,None])+base[q]*mix[:,None]
orm[...,1][q]=(.54+.046*grain+.14*dirt[q])*(1-mix)+orm[...,1][q]*mix
orm[...,2][q]*=mix
for name,data in [('Zingut',ink),('ZingutORM',orm)]:
 cv2.imwrite('T_'+name+'.png',(np.clip(bleed(data,valid|(orm[...,1]>.93)),0,1)[::-1,:,::-1]*255+.5).astype('u1'))
print(np.count_nonzero(q))
