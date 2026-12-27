"""Dry civilian rotor and turbine study. No samples or spatial processing."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import hashlib,json
root=Path(__file__).parent
rate=48000
duration=12
n=rate*duration
t=np.arange(n)/rate
f=np.fft.rfftfreq(n,1/rate)
rng=np.random.default_rng(413019)
tau=2*np.pi
def sine(cycles,offset=0):
    return np.sin(tau*cycles*t/duration+offset)
def rms(x):
    return np.sqrt(np.mean(x*x))
def band(lo,hi):
    spectrum=np.fft.rfft(rng.normal(size=n))
    response=(1-np.exp(-(f/lo)**4))*np.exp(-(f/hi)**4)
    signal=np.fft.irfft(spectrum*response,n)
    return signal/rms(signal)
def pulse(phase,at,width):
    return np.exp((np.cos(tau*(phase-at))-1)/(tau*width)**2)
def db(x):
    return float(20*np.log10(max(1e-12,x)))
# 66 complete revolutions. Every source, including the turbulence, is circular.
load=.50*sine(1,.2)+.32*sine(3,3.8)+.18*sine(5,1.2)
turns=5.5*t+.009*sine(3)+.003*sine(9,.4)
phase=3*turns+.012*sine(17,.7)+.003*sine(89)
blade=1+.12*np.cos(tau*turns)+.045*sine(27)+.05*sine(49,2)
edge=pulse(phase,.16,.031)
body=pulse(phase,.225,.079)
release=pulse(phase,.363,.087)
thump=(.67*body-.51*release-.15*pulse(phase,.058,.075))*(1+.11*load)
slap=(edge-.82*pulse(phase,.199,.037))*(.48+.09*load)
impulse=(thump+slap)*blade
# Pressure fronts excite the skin, followed by blade wash.
resp=1.0/(1+(36/np.maximum(f,.01))**4)**.5
for center,width,amount in [(67,18,.44),(116,22,.48),(210,36,.25)]:
    resp+=amount*np.exp(-.5*((f-center)/width)**2)
rotor=np.fft.irfft(np.fft.rfft(impulse)*resp,n)
wash=(.052+.25*body+.08*release)*band(52,245)+(.016+.124*edge+.043*body)*band(180,760)
wash+=(.004+.032*edge+.014*body)*band(680,3250)
# Gear drive and blade-pass fluctuations feed the gas-generator harmonics.
def mechanical(hz,depth):
    return tau*round(duration*hz)*t/duration+depth*(5*sine(1)+2*sine(3,2)+.68*sine(13)+.13*sine(61))
shaft=mechanical(375,1.4)
drive=mechanical(106.5,.4)
turbine=(.022*np.sin(shaft)+.014*np.sin(2*shaft+.4)+.007*np.sin(4*shaft+.1)+.004*np.sin(7*shaft))
turbine+=(.021*band(320,1350)+.009*band(1250,4260)+.003*band(4500,7600))
turbine*=1+.19*load+.06*sine(33)+.09*np.sin(tau*phase)
tail=.026*np.sin(drive)+.014*np.sin(2*drive)+.009*np.sin(3*drive+.7)
x=rotor+wash*blade*(1+.13*load)+turbine+tail
x=np.tanh(1.19*x)
x=np.fft.irfft(np.fft.rfft(x)*(1-np.exp(-(f/27)**4))*np.exp(-(f/9350)**6),n)
x*=10**(-17/20)/rms(x)
# Choose an ordinary zero crossing close to the origin. Do not duplicate the endpoint.
cross=np.where((x[:-1]<0)&(x[1:]>=0))[0]
cross=cross[cross<n-2]
i=cross[np.argmin(np.abs(x[cross+1]-x[cross])+.5*np.abs(x[cross+2]-2*x[cross+1]+x[cross]))]
x=np.roll(x,-i-1)
x[[0,-1]]=0
path=root/'HelicopterRotor.wav'
wavfile.write(path,rate,np.round(x*32767).astype('<i2'))
sr,pcm=wavfile.read(path)
assert pcm.ndim==1 and pcm.dtype==np.int16 and sr==48000 and len(pcm)==n
y=pcm.astype(float)/32768
true_peak=np.max(np.abs(resample_poly(y,4,1,padtype='wrap')))
d=np.diff(np.r_[y,y[0]])
envelope=np.abs(np.fft.rfft(y*y))
passage=f[(f>=12)&(f<=20)][np.argmax(envelope[(f>=12)&(f<=20)])]
levels=[db(rms(frame)) for frame in y.reshape(-1,rate//4)]
assert true_peak<.94 and abs(d[-1])<np.std(d) and passage==16.5
stats=dict(rate=sr,seconds=duration,channels=1,pcm_bits=16,frames=len(pcm),peak_dbfs=db(np.max(abs(y))),true_peak_dbtp=db(true_peak),rms_dbfs=db(rms(y)),quarter_second_rms_range_dbfs=[min(levels),max(levels)],dc=float(np.mean(y)),seam_step=float(d[-1]),step_rms=float(rms(d)),seam_curvature=float(d[0]-d[-1]),blade_pass_hz=float(passage),rpm=float(passage*60/3),passes=int(passage*duration),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
(root/'measurements.json').write_text(json.dumps(stats,indent=2))
print(stats)
