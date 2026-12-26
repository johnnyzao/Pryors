"""Pictures for the ground materials: T_LandMix from masks.mjs, and T_GroundNoise, which repeats: three octaves in red, one in green, 32 cells."""
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
raw = HERE/'mask.raw'
Image.fromarray(np.frombuffer(raw.read_bytes(), 'u1').reshape(1024, 1024, 3)).save(HERE/'tex/T_LandMix.png'); raw.unlink()


def octave(cells, seed, size=512):
    v = np.random.default_rng(seed).random((cells, cells)); t = np.arange(size)*cells/size; i = t.astype(int); f = t - i; f = f*f*(3 - 2*f); j = (i + 1) % cells
    top = v[i][:, i]*(1 - f) + v[i][:, j]*f; low = v[j][:, i]*(1 - f) + v[j][:, j]*f
    return top*(1 - f)[:, None] + low*f[:, None]


a = octave(32, 1); b = .55*a + .3*octave(64, 2) + .15*octave(160, 3)
Image.fromarray((np.dstack([b, a, np.zeros_like(a)])*255 + .5).astype('u1')).save(HERE/'tex/T_GroundNoise.png')
