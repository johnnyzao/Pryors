"""Seven mono engine layers of each police car from its ElevenLabs takes. Run from the project root:

python -B Assets/Vehicles/Audio/Engines/Sources/police.py [out folder] [cars]"""
import shutil, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt
sys.path.insert(0, ".agents/skills/pryors-sound/scripts")
from clean_sound import read, SR
BANK = Path("Assets/Vehicles/Audio/Engines")
HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else BANK
filt = lambda x, f, kind, n=2: sosfiltfilt(butter(n, f, kind, fs=SR, output="sos"), x)
rms = lambda x: float(np.sqrt((x ** 2).mean()))
db = lambda v: 20 * np.log10(v + 1e-12)
amp = lambda v: 10 ** (v / 20)

# take, pulse of the take in Hz and speed; the main note of the load is the strongest order times the speed
CARS = {
    "Karsen_Scout": dict(slug="karsen", load="load4", pulse=54.6, speed=1.45, comb=.45, drive=.8, tilt=2.2, top=4200, exhaust=430,
                         air="load1", band=(620, 3600), idle="start1", idle_pulse=52., idle_speed=1.0, idle_tilt=2.2, idle_top=3500,
                         bass=((48, .9), (96, .55), (144, .2)), catch=1.00, crank=-24.5, bark=-12.5),
    "Adler_Blitz": dict(slug="adler", load="load1", pulse=67.1, speed=1.75, comb=.35, ease=.5, drive=1.3, tilt=1.3, top=6000, exhaust=520,
                        air="load1", band=(700, 4600), idle="start1", starter="start4", idle_pulse=54.2, idle_speed=1.2, idle_tilt=6., idle_top=4500,
                        bass=((59, .75), (118, .8), (177, .3)), catch=.90, crank=-24.5, bark=-12.5),
    "Stahl_Vektor": dict(slug="stahl", load="load1", pulse=42.6, speed=1.2, comb=0., drive=1.8, tilt=3.4, top=4200, exhaust=380,
                         air="load4", band=(480, 2800), idle="start2", idle_pulse=42.2, idle_speed=.86, idle_tilt=3.6, idle_top=3000,
                         bass=((41, 1.), (82, .75), (123, .4)), catch=.85, crank=-24.5, bark=-10.5, kick=4.5),
}


def at(x, position):
    """Band-limited read at any position."""
    return np.interp(position * 4, np.arange(len(x) * 4), resample_poly(x, 4, 1))


def steady(x, guess):
    """Hold the pulse at guess Hz by following its period."""
    y, w, t, f = filt(x, (guess * .6, guess * 3.4), "bandpass"), SR // 2, [], []
    for i in range(0, len(y) - w, w // 4):
        q = y[i:i + w] * np.hanning(w)
        r = fftconvolve(q, q[::-1])[w - 1:]
        lo, hi = int(SR / guess / 1.06), int(SR / guess / .94) + 1
        k = lo + int(r[lo:hi].argmax())
        a, b, c = r[k - 1:k + 2]
        t.append(i + w / 2); f.append(SR / (k + .5 * (a - c) / (a - 2 * b + c)))
    f = np.convolve(np.pad(f, 2, "edge"), np.ones(5) / 5, "valid")
    phase = np.cumsum(np.interp(np.arange(len(x)), t, f) / guess)
    print(f"   pulse {min(f):.2f} to {max(f):.2f} Hz, held at {guess}")
    return at(x, np.interp(np.arange(phase[0], phase[-1]), phase, np.arange(len(x))))


def fast(x, k):
    if k > 1: x = filt(x, min(20000, 20000 / k), "lowpass", 4)
    return at(x, np.arange(0, len(x) - 1, k))


def loop(x, seconds, fade=.18, piece=1.1, period=None):
    """Exact length: pieces of the take joined in phase, then the end joined to the start. Keeps the best of several starts."""
    N, F, P = round(seconds * SR), round(fade * SR), round(piece * SR)
    span = round(3.2 * SR / period) if period else 2400
    def join(a, b):
        c = max(0, a @ b / np.sqrt((a @ a) * (b @ b) + 1e-12)); u = np.sin(np.pi / 2 * np.arange(F) / F) ** 2
        return (a * (1 - u) + b * u) / np.sqrt((1 - u) ** 2 + u ** 2 + 2 * c * u * (1 - u))
    def match(ref, z):
        c = fftconvolve(z, ref[::-1], "valid"); e = fftconvolve(z ** 2, np.ones(len(ref)), "valid")
        return c / np.sqrt(np.maximum(e, 1e-9) * (ref @ ref) + 1e-12)
    best = None
    for start in np.linspace(0, len(x) - 2 * P - F - 1, 9).astype(int):
        y, used, like = x[start:start + P + F].copy(), [start], []
        while len(y) < N + F + span:
            s = match(y[-F:], x[:len(x) - P - F])
            for u in used[-3:]: s[max(0, u - SR // 4):u + SR // 4] -= .3
            p = int(s.argmax()); used.append(p); like.append(round(float(s[p]), 2))
            y = np.r_[y[:-F], join(y[-F:], x[p:p + F]), x[p + F:p + P + F]]
        s = match(y[:F], y[N - span:N + span + F]); n = N - span + int(s.argmax()); like.append(round(float(s.max()), 2))
        if best is None or min(like) > best[0]: best = min(like), like, n, y
    _, like, n, y = best
    body = y[:n].copy(); body[:F] = join(y[n:n + F], y[:F])
    print(f"   {seconds:.2f} s, joins {like}, length x{n / N:.4f}")
    return np.interp(np.arange(N) * n / N, np.arange(n + 1), np.r_[body, body[0]])


def even(x, seconds=.12):
    """Take out slow swells, circular."""
    w = int(seconds * SR); h = np.fft.rfft(np.r_[np.hanning(w), np.zeros(len(x) - w)] / np.hanning(w).sum())
    e = np.sqrt(np.maximum(np.fft.irfft(np.fft.rfft(x ** 2) * h, len(x)), 1e-9))
    return x * (rms(x) / np.roll(e, -w // 2)) ** .7


def tone(x, tilt, high, drive=0., hinge=420):
    """Harmonics from the pulse itself, then more treble and a soft ceiling."""
    if drive:
        z = drive * x / rms(x); x = np.tanh(z + .35) - np.tanh(.35)
        x = filt(x, 24, "highpass", 1)
    return filt(x + tilt * filt(x, hinge, "highpass", 1), high, "lowpass", 1)


def save(car, layer, x, level, peak):
    x = x - x.mean(); x = x * amp(level) / rms(x); top = amp(peak); k = .65 * top
    for _ in range(4):
        if abs(x).max() > top: x = np.where(abs(x) > k, np.sign(x) * (k + (top - k) * np.tanh((abs(x) - k) / (top - k))), x)
        x = x * min(amp(level) / rms(x), top / abs(x).max())
    sf.write(OUT / f"{car}_{layer}.wav", x, SR, "PCM_16")
    print(f"   {layer:9}{len(x) / SR:.3f} s peak {db(abs(x).max()):.1f} rms {db(rms(x)):.1f} join {abs(x[0] - x[-1]) / np.percentile(abs(np.diff(x)), 99):.2f}")
    return x


def build(car, c):
    print(car); src = HERE / c["slug"] / "Originals"; org = lambda n: read(str(src / f"{n}.mp3"))
    g = steady(org(c["load"])[SR // 4:-SR // 5], c["pulse"])
    if c["comb"]:  # favours the equal firings over the half orders
        T = round(SR / c["pulse"] / 2); h = g.copy(); h[T:-T] += c["comb"] * (g[:-2 * T] + g[2 * T:]); g = h
    if c.get("ease"):  # one order alone sounds like a horn: the others come up beside it
        g = g - c["ease"] * filt(g, (2 * c["pulse"] - 5, 2 * c["pulse"] + 5), "bandpass", 1)
    quick = filt(fast(g, c["speed"]), 45, "highpass")
    main = loop(tone(quick, c["tilt"], c["top"], c["drive"]), 6.32, period=c["pulse"] * c["speed"])
    main = even(main); save(car, "Torque", main, -16.6, -5)
    save(car, "Exhaust", filt(np.tile(main, 3), c["exhaust"], "lowpass", 1)[len(main):2 * len(main)], -15.4, -4.5)
    base = c["bass"][0][0]; n = round(SR * round(.3 * base) / base); t = np.arange(n) / n * round(.3 * base)
    save(car, "Bass", sum(a * np.sin(2 * np.pi * f / base * t + p) for (f, a), p in zip(c["bass"], (0, .6, 1.3))), -13.7, -5)
    air = org(c["air"])[SR // 4:-SR // 5]; lo, hi = c["band"]
    save(car, "Intake", even(loop(filt(filt(fast(air, 1.5), lo, "highpass", 4), hi, "lowpass", 2), 4., piece=.9)), -15.9, -3.2)
    shutil.copyfile(BANK / "Tartan_Mulligan_Shift.wav", OUT / f"{car}_Shift.wav")

    s = org(c["idle"])
    def fires(x):                                                          # the weight of the engine tells it from the starter
        e = np.sqrt(np.convolve(filt(x, 150, "lowpass") ** 2, np.ones(1440) / 1440, "same")); return int(np.flatnonzero(e > .3 * e.max())[0])
    first = fires(s)
    voice = lambda x: filt(tone(x, c["idle_tilt"], c["idle_top"], hinge=260), 26, "highpass")
    body = steady(s[first + int(1.7 * SR):int(6.7 * SR)], c["idle_pulse"])
    idle = save(car, "Idle", even(loop(voice(fast(body, c["idle_speed"])), 6., piece=1.3, period=c["idle_pulse"] * c["idle_speed"]), .3), -22.4, -10)
    run = voice(at(s, np.arange(first, 7 * SR, c["idle_speed"])))
    s = org(c.get("starter", c["idle"])); first = fires(s); crank = voice(filt(s, 150, "highpass"))[:first + 960]
    y = np.sqrt(np.convolve(crank ** 2, np.ones(960) / 960, "same")); begin = int(np.flatnonzero(y > .35 * np.median(y[y > .1 * y[:-2400].max()]))[0]); begin = max(0, begin - 480)
    print(f"   starter from {begin / SR:.2f} s, engine at {first / SR:.2f} s of the take")
    crank = crank[begin:]; first -= begin
    q = int(c["catch"] * SR); have = crank[max(0, first - q):first + 480].copy(); k = q + 480 - len(have)
    if k > 0:  # a longer starter: jump back inside its own turning, where both places agree best
        F = 1200; w = crank[:first + 480]; best = (-2,)
        for lag in range(k, k + 2400, 12):
            for i in range(int(.04 * SR), len(w) - lag - F - 2400, 240):
                a, b = w[i + lag:i + lag + F], w[i:i + F]; r = a @ b / np.sqrt((a @ a) * (b @ b) + 1e-12)
                if r > best[0]: best = (r, i, lag)
        r, i, lag = best; u = np.sin(np.linspace(0, np.pi / 2, F)); print(f"   starter made {lag / SR:.2f} s longer, likeness {r:.2f}")
        have = np.r_[w[:i + lag], w[i + lag:i + lag + F] * u[::-1] + w[i:i + F] * u, w[i + F:]][-(q + 480):]
    live = np.sqrt(np.convolve(have ** 2, np.ones(2400) / 2400, "same")); have *= (amp(c["crank"]) / np.maximum(live, amp(c["crank"]) / 60)) ** .85
    have *= amp(c["crank"]) / rms(have); have[:960] *= np.linspace(0, 1, 960); have[-960:] *= np.cos(np.linspace(0, np.pi / 2, 960))
    n = int(1.7 * SR); run = run[:n].copy(); run *= amp(-22.4) / rms(run[int(1.2 * SR):n])
    env = np.sqrt(np.convolve(run ** 2, np.ones(2400) / 2400, "same")); most = amp(c["bark"])
    run *= np.minimum(1, most / np.maximum(env, 1e-6)) ** .85; run *= amp(np.interp(np.arange(n) / SR, [0, .45, 1.], [c.get("kick", 0), c.get("kick", 0), 0])); run[:480] *= np.sin(np.linspace(0, np.pi / 2, 480))
    k = np.zeros(q + n); k[:len(have)] += have; k[q:] += run; m = int(.2 * SR); k[-m:] *= np.cos(np.linspace(0, np.pi / 2, m))
    save(car, "KeyStart", k, min(-20.2, db(rms(k))), -5.2)
    print("   start /.1s", *[int(db(rms(k[i:i + 4800]))) for i in range(0, len(k) - 2400, 4800)])


if __name__ == "__main__":
    for car in sys.argv[2:] or CARS: build(car, CARS[car])
