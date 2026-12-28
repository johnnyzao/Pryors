"""Police archive, proposal Calha: a steel drawer slides out, then one file leaves the row.

python Assets/Shared/Audio/Furniture/records.py [folder]"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / ".agents/skills/pryors-sound/scripts"))
import clean_sound as c

SR = 48000


def cut(name, start, length, high, low, rise, fade, flat):
    """One slide out of a take, with its level evened out by `flat`."""
    x = c.read(str(HERE / "raw" / f"{name}.mp3"))
    s = x[int(start*SR):int((start+length)*SR)].copy()
    s = np.pad(s, (0, int(length*SR)-len(s)))
    s = sosfiltfilt(butter(2, [high, low], "band", fs=SR, output="sos"), s)
    w = int(.05*SR)
    s /= (np.sqrt(np.convolve(s**2, np.hanning(w)/np.hanning(w).sum(), "same"))+1e-4)**flat
    i, j = int(rise*SR), int(fade*SR)
    s[:i] *= np.sin(np.linspace(0, np.pi/2, i))**2
    s[-j:] *= np.cos(np.linspace(0, np.pi/2, j))**2
    return s*10**((-20-c.loudness(s))/20)


y = np.zeros(int(1.2*SR))
# Seconds from the end of the wait, as in PryorsRecords.cpp: the drawer, then the file.
for sound, at, gain in ((cut("carril3", .1, .6, 90, 4200, .05, .3, .75), .01, 0),
                        (cut("papel2", .26, .32, 260, 5200, .04, .2, .7), .74, -5)):
    i = int(at*SR)
    y[i:i+len(sound)] += sound*10**(gain/20)
y *= 10**((-22-c.loudness(y))/20)
k = abs(y) > .45
y[k] = np.sign(y[k])*(.45+.17*np.tanh((abs(y[k])-.45)/.17))
y[:2] = y[-240:] = 0
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
folder.mkdir(parents=True, exist_ok=True)
sf.write(folder / "Drawer_Records.wav", y, SR, subtype="PCM_16")
