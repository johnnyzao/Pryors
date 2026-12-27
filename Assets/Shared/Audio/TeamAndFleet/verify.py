import sys,pathlib,json,io,contextlib
import numpy as np,soundfile as sf
from scipy import signal
from types import SimpleNamespace
w=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(w.parents[3]/'.agents/skills/pryors-sound/scripts'))
import clean_sound as c
sr=c.SR
out=w
takes=['','32143','12412','44444','22222','12434','13424','11411','22222','12341','44444','32413','12431','21342','14321','24312']
levels=[0,-20,-19,-22,-21,-17,-18,-21,-19,-22,-19,-16,-19,-15,-18,-15]
gains=[0,.14,.14,.14,.14,.18,.18,.14,.14,.14,.16,.16,.19,.093,.19,.093]
used=set()
def raw(n,k):
    key=f'{n:02}_{k}'
    used.add(key)
    return c.read(str(w/'raw'/f'{key}.mp3'))
def shape(x,shift,lp,hp):
    x=signal.resample(x,round(len(x)*2**(-shift/12)))
    return signal.sosfilt(signal.butter(2,[hp,lp],fs=sr,btype='bandpass',output='sos'),x)
def periodic(x,n,k,shift,lp,hp):
    if n==9:
        z=shape(x,shift-1,min(lp,9500),185)[960:-960]
        env=np.sqrt(signal.fftconvolve(z*z,np.ones(4600)/4600,mode='same').clip(1e-10))
        z*=np.clip((np.median(env)/env)**.68,.4,2)
        width=2800
        amp=np.linspace(0,np.pi/2,width)
        z=np.r_[z[width:-width],z[-width:]*np.cos(amp)+z[:width]*np.sin(amp)]
    else:
        a,b=({1:(.439,.601),2:(.49,.77),3:(.57,.745),4:(.419,.612)} if n==5 else {1:(.404,.452),2:(.392,.467),3:(.49,.754),4:(.426,.531)})[k]
        y=shape(x[int(sr*a):int(sr*b)],shift,lp,hp)[96:]
        width=min(950,len(y)//4)
        match=signal.correlate(y,y[:width],mode='valid')/np.sqrt(signal.fftconvolve(y*y,np.ones(width),mode='valid').clip(1e-10))
        low=len(y)//2
        end=low+np.argmax(match[low:])
        blend=np.sin(np.linspace(0,np.pi/2,width))**2
        z=np.r_[y[width:end],y[end:end+width]*(1-blend)+y[:width]*blend]
        z=np.tile(z,max(1,round(.8*sr/len(z))))
    cross=np.flatnonzero((z[:-1]<0)&(z[1:]>=0))
    j=cross[np.argmin(abs(z[cross])+abs(z[cross+1]))]
    z=np.roll(z,-j-1)
    z[0]=z[-1]=0
    return z
def build(n,v):
    k=int(takes[n][v])
    shift=[0,-2.6,.6,-1.2,1.35][v]
    lp=[15400,11500,12800,3700,16400][v]
    hp=[70,48,93,76,120][v]
    tail=[1,1.32,.62,.9,.82][v]
    if n in [5,6,9]:return periodic(raw(n,k),n,k,shift*.65,lp,hp)
    y=np.zeros(round(sr*{1:.2,2:.37,3:.37,4:.21,7:.46,8:.47,10:.31,11:.58,12:.43,13:.65,14:.48,15:.65}[n]))
    def add(idx,t,at,pre,post,db=0,pitch=0,low=18000,high=40):
        x=raw(idx,t)
        s,p=c.hit(x,pre,post*tail,shift+pitch,min(lp,low),max(hp,high))
        start=round(at*sr)-p
        s=s[max(0,-start):]
        start=max(0,start)
        s=s[:len(y)-start]
        y[start:start+len(s)]+=s*10**(db/20)
    if n in [1,2]:add(1,int(takes[1][v]),.036,.022,.073,low=10500)
    if n==2:add(2,k,.192,.025,.092,-.3,-2,10000)
    if n==3:add(3,k,.189,.176,.082,low=11800)
    if n==4:add(4,k,.061,.041,.092,low=10700)
    if n==7:add(7,k,.176 if k==1 else .018,.159,.178,low=13900)
    if n==8:
        add(8,k,.041,.033,.325,low=12800)
        # Recut the wrench's own attack as the hammer loaded by the wheel nut.
        body=y.copy()
        y*=.27
        for j in range([7,8,5,7,6][v]):
            pos=round(sr*(.018+[.029,.034,.027,.03,.032][v]*j+.0005*j*j))
            seg=body[int(.024*sr):int(.075*sr)]
            seg=signal.resample(seg,int(len(seg)*(1+.018*j)))
            seg*=np.exp(-np.arange(len(seg))/(sr*.013))
            seg[-150:]*=np.linspace(1,0,150)
            y[pos:pos+len(seg)]+=seg*(1.9-.11*j)
    if n==10:
        add(10,4,.044,.02,.133,0,1.5)
        add(2,int(takes[2][v]),.044,.02,.088,-3,-5,9000)
    if n==11:
        add(13,k,.058,.044,.32,0,-3.4,5800)
        add(14,int('41414'[v]),.058,.026,.153,-2,.5,11500)
        add(2,int(takes[2][v]),.058,.017,.089,-2.5,-7,11000)
    if n in [12,14]:
        add(n,k,.078,.068,.25)
        add(2,int(takes[2][v]),.078,.015,.075,-8,-4,9400)
    if n in [13,15]: add(n,k,.106,.1,.414,0,-1.4 if n==15 else 0)
    y[:2]=y[-240:]=0
    return y

def render(n,v):
    y=build(n,v)
    for _ in range(6):
        y*=10**((levels[n]-c.loudness(y))/20)
        mask=abs(y)>.56
        y[mask]=np.sign(y[mask])*(.56+.23*np.tanh((abs(y[mask])-.56)/.23))
    return np.round(y*32767).astype('int16')

if __name__=='__main__':
    for cue in json.loads((w/'recipes.json').read_text()):
        used.clear()
        x=render(cue['event'],cue['choice']-1)
        original,rate=sf.read(w/cue['file'],dtype='int16')
        assert sr==rate and np.array_equal(x,original),cue['file']
        assert sorted(used)==[source['name'] for source in cue['takes']]
    print('PASS 15 approved masters and sources')
