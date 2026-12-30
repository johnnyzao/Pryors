"""Police siren loop from one ElevenLabs take: lowered, each note held longer with its own recording, and closed without a seam."""
import pathlib
import soundfile as sf,numpy as np
from scipy import signal as g
HERE=pathlib.Path(__file__).resolve().parent
SR=48000;y,s=sf.read(str(HERE/'raw/16_3.mp3'),always_2d=True);y=y.mean(1)
P=435/481.5                                    # low note at 435 Hz, the high one follows at the same interval
x=g.resample_poly(y,int(round(SR/P/10)),s//10);x=g.sosfilt(g.butter(2,150,'hp',fs=SR,output='sos'),x)
def note(z,n=2048):
  f=abs(np.fft.rfft(z*np.hanning(len(z)),1<<16));k=np.arange(len(f))*SR/(1<<16);b=lambda a:sum(f[(k>a*m-12)&(k<a*m+12)].max() for m in(1,2,3));return b(581)-b(435)
h=240;D=np.array([note(x[i:i+1440]) for i in range(0,len(x)-1440,h)]);S=[i*h+720 for i in range(1,len(D)) if (D[i-1]<0)!=(D[i]<0)]
S=[a for a in S if 1.5*SR<a<7*SR]
def match(a,b,w,m=400):                              # best match of the waveform near b with the waveform at a
  t=x[a:a+w];r=x[b-m:b+m+w];c=g.correlate(r,t,'valid')/np.sqrt(g.fftconvolve(r*r,np.ones(w),'valid').clip(1e-9)*(t*t).sum());return b-m+int(c.argmax()),float(c.max())
def join(o,v,w):                              # both sides are in phase, so the fades add to one
  f=np.linspace(0,1,w);return np.r_[o[:-w],o[-w:]*(1-f)+v[:w]*f,v[w:]]
def held(a,b,target,w=960):                     # a..b with the middle of the note held until it lasts `target`
  o=x[a:b+w].copy();q=[];l0=a+int(.30*(b-a));l1=a+int(.72*(b-a));missing=target-(b-a)
  o=x[a:l1+w].copy()
  for _ in range(12):
    if missing<700:break                          # less than a few periods left: the note is long enough
    j,c=match(l1,l1-min(max(missing,1400),l1-l0),w,600);q.append(c);missing-=l1-j;o=join(o,x[j:l1+w],w)
  return np.r_[o[:-w],x[l1:b]],q
lo=next(i for i,a in enumerate(S) if D[min(len(D)-1,(a-720)//h+8)]<0);cy=[];N=int(.70*SR)
for i in range(lo,lo+4):
  z,q=held(S[i],S[i+1],N);cy.append(z)
a=np.concatenate(cy);w=960                     # contiguous notes: the joins between them are the recorded ones
e,c=match(S[lo],S[lo+4],w)
f=np.linspace(0,1,w);d=e-S[lo+4]
a=np.r_[a,x[S[lo+4]:e+w]] if d>=0 else np.r_[a[:d],x[e:e+w]]
a[:w]=a[:w]*f+a[-w:]*(1-f);a=a[:-w]
env=np.sqrt(g.fftconvolve(np.r_[a,a,a]**2,np.ones(4800)/4800,'same').clip(1e-9))[len(a):2*len(a)];a=a*(np.median(env)/env)**.7
z=np.flatnonzero((a[:-1]<0)&(a[1:]>=0));a=np.roll(a,-int(z[abs(a[z]).argmin()])-1)
a*=10**(-17.5/20)/np.sqrt((a**2).mean());assert abs(a).max()<.89;out=np.round(a*32767).astype('int16');
if __name__=='__main__':
  have,r=sf.read(HERE/'TF_PoliceSiren.wav',dtype='int16');assert r==SR and np.array_equal(have,out);print('PASS siren master and source')
