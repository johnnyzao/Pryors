"""The parts of the approved base: name, centre and triangles."""
import numpy as np
from pathlib import Path
_d=np.load(Path(__file__).resolve().parents[1]/'Base/levels.npz');names={}
_p,_t=_d['p0'],_d['part0'];_c=_d['chart0'].astype(str);cen={}
for _i in np.unique(_t):
    m=_t==_i;names[_i]=_c[m][0].split('/')[0];q=_p[m].reshape(-1,3);cen[_i]=(q.min(0)+q.max(0))/2
names[68]='stub';cen[28]=np.array((19.27,0,8.905))
def centres(L):return _d[f'p{L}'].mean(1),_d[f'part{L}']
