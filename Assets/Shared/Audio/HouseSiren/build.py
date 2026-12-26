"""Cuts a seamless loop out of one take of each siren family. Start and end are where the sound looks the same."""
import sys,numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import stft
sys.path.insert(0,'.agents/skills/pryors-sound/scripts')
from clean_sound import read,SR,loudness
O=Path('Assets/Shared/Audio/HouseSiren'); (O/'loops').mkdir(exist_ok=True)
P={'duas':('duas1',.25,3.75,1.2),'trompa':('trompa4',.25,4.75,3.4),'piezo':('piezo2',.2,3.8,1.2),'sino':('sino1',.5,2.3,.9),'grave':('grave4',.3,3.75,1.2)}
HOP=240; FADE=int(.03*SR)
for name,(take,a,b,least) in P.items():
    x=read(str(O/'raw'/(take+'.mp3'))); x=x[int(a*SR):int(b*SR)]
    _,_,Z=stft(x,SR,nperseg=2048,noverlap=2048-HOP); S=np.log(abs(Z)+1e-5); W=30
    n=S.shape[1]-W; best=(9e9,0,0)
    for i in range(0,n,2):
        A=S[:,i:i+W]
        for j in range(i+int(least*SR/HOP),n):
            d=((A-S[:,j:j+W])**2).mean()
            if d<best[0]-.0: best=(d,i,j)
    d,i,j=best; s,e=i*HOP+FADE,j*HOP+FADE
    # fine alignment of the wave itself, within 10 ms
    A=x[s:s+FADE*2]; c=[(np.dot(A,x[e+k:e+k+len(A)])/(np.linalg.norm(A)*np.linalg.norm(x[e+k:e+k+len(A)])+1e-9),k) for k in range(-480,481) if e+k+len(A)<=len(x)]
    r,k=max(c); e+=k
    y=x[s:e].copy(); w=np.sin(np.linspace(0,np.pi/2,FADE))**2 if r>.5 else None
    t=np.linspace(0,1,FADE); f,g=(t,1-t) if r>.5 else (np.sin(t*np.pi/2),np.cos(t*np.pi/2))
    y[:FADE]=x[s:s+FADE]*f+x[e:e+FADE]*g
    g=10**((-20-loudness(np.tile(y,3)))/20); y*=g; pk=abs(y).max()
    if pk>.9: y*=.9/pk
    step=abs(np.diff(np.r_[y[-200:],y[:200]])).max()/abs(np.diff(y)).max()
    wavfile.write(O/'loops'/(name+'.wav'),SR,(y*32767).round().astype(np.int16))
    print(f'{name:7} {take} {len(y)/SR:.2f}s like {d:.2f} corr {r:.2f} loud {loudness(np.tile(y,3)):.1f} peak {abs(y).max():.2f} seam/inner step {step:.2f}')
