"""Check texture set encoding and tile boundaries at physical frequency."""
import json, hashlib, numpy as np
from PIL import Image
from pathlib import Path
D=Path(__file__).parent.resolve()
report={}
for key,span in [('tile',1.2),('floor',2.4),('enamel',2)]:
    group=report[key]={'metres':span,'channels':{}}
    for chan in ['basecolor','normal','orm']:
        f=D/f'{key}_{chan}.png'
        img=Image.open(f)
        assert img.mode=='RGB' and img.size==(1024,1024)
        v=np.asarray(img,dtype=float)
        if chan=='normal':
            length=np.linalg.norm(v/127.5-1,axis=-1)
            assert np.max(abs(length-1))<.015
            assert np.min(v[:,:,2])>127
        if chan=='orm' and key!='enamel':assert np.max(v[:,:,2])==0
        if chan=='orm' and key=='enamel':assert .00005<np.mean(v[:,:,2]>32)<.06
        seams=[]
        for axis in (0,1):
            delta=abs(v-np.roll(v,1,axis)).mean(axis=(1-axis,2))
            inner=np.arange(1,6)*1024/6
            peak=max(delta)
            # Compare a periodic joint against all internal joints at the same phase.
            if key=='enamel':
                assert delta[0]<6 and np.isfinite(peak)
            else:
                assert delta[0]<1.25*np.median(delta[inner.round().astype(int)])
            seams.append([round(float(x),2) for x in (delta[0],np.median(delta[inner.round().astype(int)]),peak)])
        group['channels'][chan]=dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                                    mean=v.mean(axis=(0,1)).round(2).tolist(),seam_inner_peak=seams)
        print(key,chan,group['channels'][chan]['mean'],seams)
(D/'manifest.json').write_text(json.dumps(report,indent=2))
