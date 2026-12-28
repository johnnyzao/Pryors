"""Rebuild the approved sounds of the R-38, T-45, LB-6 and G-200 from their takes and recipes.

python Tools/Audio/build_trial_sounds.py [--check] [R38 ...]
Reads Assets/Equipment/Weapons/<ID>/Audio/recipe.json and raw/, writes Audio/Chosen/. --check only compares.
The R-38 reload is put together from its approved parts in Audio/Parts/.
"""
import argparse
import io
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import butter, medfilt, resample, sosfilt, sosfiltfilt
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
WEAPONS = ROOT / "Assets/Equipment/Weapons"
sys.path.insert(0, str(ROOT / ".agents/skills/pryors-sound/scripts"))
import clean_sound as c  # noqa: E402

SR = 48000


def take(name):
    return c.read(str(next(WEAPONS.glob(f"*/Audio/raw/{name}.mp3"))))


def envelope(x, h):
    return np.sqrt(np.convolve(x**2, np.ones(h) / h, "same"))


def pitch(x, tone):
    return resample(x, int(len(x) * 2 ** (-tone / 12))) if tone else x


def band(x, kind, hz, order=2):
    return sosfilt(butter(order, hz, kind, fs=SR, output="sos"), x)


def rms(x):
    return np.sqrt((x**2).sum())


def decay(x, ms):
    return x * 10 ** (-np.arange(len(x)) / (ms / 1000 * SR))


def hit(x, seconds):
    e = envelope(x, 96)
    peak = int(e.argmax())
    a, low = peak, e[peak] * 10 ** (-14 / 20)
    while a > max(0, peak - int(.02 * SR)) and e[a] > low:
        a -= 1
    a = max(0, a - int(.002 * SR))
    y = x[a:a + int(seconds * SR)].copy()
    y[:72] *= np.linspace(0, 1, 72)
    return y / abs(y).max()


def end(y, share=.35):
    n = int(share * len(y))
    y = y.copy()
    y[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    y[:2] = y[-240:] = 0
    return y


def mix(*parts):
    y = np.zeros(max(int(at * SR) + len(x) for x, _, at in parts))
    for x, gain, at in parts:
        i = int(at * SR)
        y[i:i + len(x)] += x * 10 ** (gain / 20)
    return y


def body(r):
    x = sosfiltfilt(butter(3, 170, "lowpass", fs=SR, output="sos"), pitch(take(r["take"]), r["tone"]))
    x = band(x, "highpass", 34)
    e = envelope(x, 960)
    peak = int(e.argmax())
    a = peak
    while a > 0 and e[a] > e[peak] * .2 and a > peak - int(.03 * SR):
        a -= 1
    y = x[a:a + SR].copy()
    y[:96] *= np.linspace(0, 1, 96)
    return decay(y, r["decay_ms"])


def shot(r):
    high = decay(hit(band(pitch(take(r["take"]), r["tone"]), "highpass", 110), r["seconds"]), r["decay_ms"])
    high = end(high, .4)
    high /= rms(high)
    if layer := r.get("layer"):
        z = decay(hit(band(take(layer["take"]), "highpass", layer["highpass"]), r["seconds"] * .6), r["decay_ms"] * .6)
        high = mix((high, 0, 0), (z / rms(z), layer["db"], 0))
        high /= rms(high)
    if r.get("lowpass"):
        high = band(high, "lowpass", r["lowpass"], 1)
    low = body(r["body"])
    share = r["body"]["share"]
    y = end(mix((high, 0, 0), (low / rms(low) * np.sqrt(share / (1 - share)), 0, .001))[:int(r["seconds"] * SR)], .4)
    # The sound as heard: one soft curve on the peaks, below the limiter of the game mix.
    q = y * 10 ** ((r["heard_db"] - c.loudness(y)) / 20)
    for _ in range(20):
        k = abs(q) > .42
        y = q.copy()
        y[k] = np.sign(q[k]) * (.42 + .32 * np.tanh((abs(q[k]) - .42) / .32))
        q = q * 10 ** (.8 * (r["heard_db"] - c.loudness(y)) / 20)
    y[0] = y[-1] = 0
    # The file whose game mix is that sound: undo compressor, limiter and the gain of the shot.
    heard, gain = y, 1.05
    y = heard / gain / 2
    for _ in range(14):
        m = c.game_mix(y, gain)
        ratio = np.where(abs(y) > 1e-5, m / np.where(abs(y) > 1e-5, y, 1), 0)
        i, ok = np.arange(len(y)), ratio > 0
        ratio = medfilt(np.interp(i, i[ok], ratio[ok]), 31)
        y = np.clip(.3 * y + .7 * heard / ratio, -.98, .98)
    return y


def fit(y, db, gain):
    y = y / abs(y).max() * .5
    for _ in range(30):
        y = y * 10 ** (.8 * (db - c.loudness(np.pad(c.game_mix(np.pad(y, (0, 2400)), gain), (0, 1)))) / 20)
        k = abs(y) > .72
        y[k] = np.sign(y[k]) * (.72 + .2 * np.tanh((abs(y[k]) - .72) / .2))
    return y


def empty(r):
    a = end(decay(hit(band(pitch(take(r["take"]), r["tone"]), "highpass", 400), .12), r["decay_ms"]))
    b = end(decay(hit(band(pitch(take(r["return"]), r["tone"] + 3), "highpass", 800), .07), r["decay_ms"] * .65))
    y = np.r_[mix((a / abs(a).max(), 0, .003), (b / abs(b).max(), r["return_db"], r["return_at"])), np.zeros(240)]
    return fit(y, r["heard_db"], .9)


def reload(r):
    y = np.zeros(round((r["cycle"] + r["tail"]) * SR))
    for contact in r["contacts"]:
        for layer in contact["layers"]:
            s = c.hit(take(layer["take"]), .008, layer["tail"], layer["tone"], 0, 70)[0].copy()
            s[0] = s[-1] = 0
            i = round(contact["at"] * SR) - int(abs(s).argmax())
            s = s[:len(y) - i]
            y[i:i + len(s)] += s * 10 ** (layer["db"] / 20)
    y[:2] = y[-240:] = 0
    return fit(y, r["heard_db"], .75)


def reload_parts(folder, r):
    y = np.zeros(round((r["cycle"] + r["tail"]) * SR))
    for name, part in r["parts"].items():
        if part["at"] is None:
            continue
        s, _ = sf.read(folder / "Parts" / f"{name}.wav")
        s = s * 10 ** ((-20 - c.loudness(s) + part["db"]) / 20)
        i = round(part["at"] * SR) - int(abs(s).argmax())
        y[i:i + len(s)] += s
    y[:2] = y[-240:] = 0
    y = fit(y, r["heard_db"], .75)
    y[0] = y[-1] = 0
    # Approved later, at its own level: the approved reload around it stays the same, sample by sample.
    for name in r.get("added", {}):
        y = np.round(y * 32768) / 32768 + sf.read(folder / "Parts" / f"{name}.wav")[0]
    return y


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("weapons", nargs="*", default=["R38", "T45", "LB6", "G200"])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for weapon in args.weapons:
        folder = WEAPONS / weapon / "Audio"
        recipe = json.loads((folder / "recipe.json").read_text(encoding="utf-8"))
        parts = "parts" in recipe["Reload"]
        for cue, y in (("Shot", shot(recipe["Shot"])), ("Empty", empty(recipe["Empty"])),
                       ("Reload", reload_parts(folder, recipe["Reload"]) if parts else reload(recipe["Reload"]))):
            y[0] = y[-1] = 0
            path = folder / "Chosen" / f"{weapon}_{cue}.wav"
            out = io.BytesIO()
            sf.write(out, y, SR, subtype="PCM_16", format="WAV")
            if args.check:
                if path.read_bytes() != out.getvalue():
                    raise SystemExit(f"FAIL {path.relative_to(ROOT)}")
            else:
                path.write_bytes(out.getvalue())
            print("OK", path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
