"""Recreate approved heist cues from the archived takes and verify the resulting WAV files."""
import hashlib, json, sys, types
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly, resample
from scipy.interpolate import CubicSpline
sys.path.insert(0, '.agents/skills/pryors-sound/scripts')
import clean_sound as c
W = Path(__file__).parent
S = c.SR

def at(t):
    return round(t * S)

def raw(name):
    return c.read(str(W / 'raw' / (name + '.mp3')))

def shape(x, h, l):
    return sosfilt(butter(3, [h, l], btype='bandpass', fs=S, output='sos'), x)

def norm(x, d):
    return x * 10 ** ((d - c.loudness(x)) / 20)

def tune(x, tone):
    return resample_poly(x, round(1000 * 2 ** (-tone / 12)), 1000)

def fade(x, a, b):
    x[:at(a)] *= np.sin(np.linspace(0, np.pi / 2, at(a))) ** 2
    x[-at(b):] *= np.cos(np.linspace(0, np.pi / 2, at(b))) ** 2
    return x

def add(y, t, x):
    i = at(t)
    assert i >= 0 and i + len(x) <= len(y)
    y[i:i + len(x)] += x

def motor(v):
    """Overlap motor strips on a circle with smooth variations in speed and pressure."""
    rng = np.random.default_rng(5911 + v)
    n = at(18)
    pools = []
    for name, left, right in [('A22', 0.666, 0.34), ('A23', 0.701, 0.372), ('A24', 0.674, 0.341)]:
        x = raw(name)
        z = np.r_[x[at(left):], x[:at(right)]]
        pools.append(z / np.sqrt(np.mean(z ** 2)))
    y = np.zeros(n)
    weights = np.zeros(n)
    p = 0
    while p < n:
        z = pools[1].copy()
        other = pools[rng.choice([0, 2])]
        m = min(len(z), len(other))
        z = z[:m] + other[:m] * rng.uniform(0.09, 0.4)
        d = rng.uniform(0.24, 0.43)
        a = rng.integers(0, len(z) - at(d))
        tone = [-0.6, -3.6, 0.4, -1.7, 1.3][v] + rng.uniform(-0.48, 0.55)
        s = tune(z[a:a + at(d)], tone)
        f = min(at(rng.uniform(0.068, 0.102)), len(s) // 3)
        win = np.ones(len(s))
        win[:f] = np.sin(np.linspace(0, np.pi / 2, f))
        win[-f:] = win[:f][::-1]
        ix = (p + np.arange(len(s))) % n
        y[ix] += s * win
        weights[ix] += win ** 2
        p += len(s) - f
    if weights.min() < 0.01:
        s = pools[1][:at(0.31)]
        win = np.sin(np.linspace(0, np.pi, len(s)))
        ix = (np.arange(len(s)) - len(s) // 2) % n
        y[ix] += s * win
        weights[ix] += win ** 2
    y /= np.sqrt(weights)
    t = np.arange(n) / S
    knots = np.r_[0, np.cumsum(rng.uniform(0.25, 0.97, 40))]
    knots = np.r_[knots[knots < 17.78], 18]
    env = rng.uniform(-2.2, 1.2, len(knots))
    env[-1] = env[0]
    y *= 10 ** (np.clip(CubicSpline(knots, env, bc_type='periodic')(t), -3, 1.8) / 20)
    y = shape(np.r_[y[-4800:], y], 115, [5100, 4500, 6200, 2300, 6400][v])[4800:]
    i = np.argmin(abs(y[:at(0.25)]) + abs(np.roll(y, 1)[:at(0.25)]))
    y = np.roll(y, -i)
    return norm(y, -21)

def mechanical(id, v):
    """Place metal transients at the bolt, roller and lid contacts."""
    tone = [0, -2.7, 0.3, -1.25, 1.5][v]
    tail = [1, 1.16, 0.65, 0.95, 0.84][v]
    lp = [11000, 7400, 9800, 2900, 13000][v]
    y = np.zeros(at({'D2': 0.95, 'D3': 0.8, 'B1': 2.4}[id]))

    def hit(name, t, db, post, shift=0, pre=0.025):
        x = raw(name)
        s, p = c.hit(x, pre, post * tail, tone + shift, lp, 48)
        add(y, t - p / S, s * 10 ** (db / 20))
    if id == 'B1':
        hit('B11', 0.085, -1, 0.27, -2)
        hit('A52', 0.085, -7, 0.14, -4, 0.065)
        r = raw('roll1')[at(0.55):at(1.59)]
        r = tune(r, -3.8 + tone * 0.55)
        r = shape(r, 60, min(lp, 4400))
        add(y, 0.43, norm(fade(r, 0.105, 0.18), -23.8))
        hit('B14', 2.035, -1, 0.29, -2, 0.12)
        hit('floor2', 2.035, -1.5, 0.295, -2)
    elif id == 'D2':
        hit('Open1', 0.06, -3, 0.235, 1.6)
        hit('Open2', 0.515, 0, 0.345, -1.7)
        hit('B21', 0.515, -5, 0.34, 1.2)
    else:
        hit('Close3', 0.115, 0, 0.4, -2.6)
        hit('B22', 0.115, -4, 0.47, 1.6)
    y = norm(y, -19 if id == 'B1' else -20)
    return y

def direct(id, meta, out):
    variant = meta['choice'].lower()
    recipe = dict(name=id, raw=str(W.resolve() / 'raw'), seconds=meta['seconds'], actions=meta['actions'], takes=1, versions={variant: meta['mix']})
    path = out / (id + '.json')
    path.write_text(json.dumps(recipe))
    c.mix(types.SimpleNamespace(recipe=str(path), out=str(out)))
    y = sf.read(out / f'{id}-{variant}-A.wav')[0]

    def lowpass(x, hz):
        return sosfilt(butter(3, hz, fs=S, output='sos'), x)
    if id == 'D1':
        a = np.flatnonzero(abs(y) > 0.0001)[0]
        y[a:14400] *= np.linspace(3.8, 1, 14400 - a)
    if id == 'A4':
        x = raw('A42')[9400:]
        z = resample(x, len(x))
        z[:400] *= np.linspace(0, 1, 400)
        z[-1200:] *= np.linspace(1, 0, 1200)
        y[:] = 0
        y[2400:2400 + len(z)] = lowpass(z, 7000)
    if id in ['A1', 'A5', 'C1', 'C3', 'D1']:
        y = lowpass(y, {'C1': 5100, 'D1': 2300}.get(id, 6200))
    y = np.where(abs(y) < 3.2e-05, 0, y)
    y[-720:] *= np.linspace(1, 0, 720)
    return norm(y, dict(A4=-21, C2=-22, C3=-21, B3=-19).get(id, -20))

def main():
    out = Path(sys.argv[1]).resolve()
    if Path('output').resolve() not in out.parents:
        raise ValueError('Choose a directory below output')
    out.mkdir(exist_ok=True, parents=True)
    for id, meta in json.loads((W / 'manifest.json').read_text())['cues'].items():
        if id == 'A2':
            x = motor(0)
        elif id in ('B1', 'D2', 'D3'):
            x = mechanical(id, 1 if id == 'B1' else 0)
        else:
            x = direct(id, meta, out)
        x[0] = x[-1] = 0
        file = out / f'Heist_{id}.wav'
        sf.write(file, np.rint(x * 32767).astype(np.int16), S)
        if hashlib.sha256(file.read_bytes()).hexdigest() != meta['sha256']:
            raise ValueError(f'Unexpected WAV hash for {id}')
    print('All heist master hashes match')
if __name__ == '__main__':
    main()
