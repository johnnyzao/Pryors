"""Rebuild the approved samples in memory. Run with python -B from the project root."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy import signal
import soundfile as sf

BANK = Path(__file__).resolve().parent
ROOT = BANK.parents[3]
sys.path.insert(0, str(ROOT / ".agents/skills/pryors-sound/scripts"))
import clean_sound as clean

RATE = clean.SR


def blend(x, seconds):
    width = int(seconds * RATE)
    weight = np.sin(np.linspace(0, np.pi / 2, width)) ** 2
    y = np.r_[x[width:-width], x[-width:] * (1 - weight) + x[:width] * weight]
    zeros = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0))
    cut = zeros[np.argmin(abs(y[zeros]) + abs(y[zeros + 1]))]
    y = np.roll(y, -cut - 1)
    y[0] = y[-1] = 0
    return y


def tone(x, shift, low, high):
    if shift:
        x = signal.resample(x, round(len(x) * 2 ** (-shift / 12)))
    return signal.sosfilt(signal.butter(2, [low, high], fs=RATE, btype="bandpass", output="sos"), x)


def level(x, db):
    return x * min(.87 / abs(x).max(), 10 ** ((db - clean.loudness(x)) / 20))


def render(number, sources):
    def read(index):
        return clean.read(str(sources[index]))

    if number in (2, 3):
        data = sf.read(sources[0], dtype="int16")[0]
        return np.pad(data, (int(number == 3), 0))
    x = read(0)
    if number == 1:
        x = tone(x[300:int(.418 * RATE)], 0, 58, 2200)
        fade = np.sin(np.linspace(0, np.pi / 2, int(.033 * RATE))) ** 2
        x[:len(fade)] *= fade
        x[-len(fade):] *= fade[::-1]
        y = level(np.pad(x, (480, 1350)), -21)
    elif number in (4, 8):
        city = number == 4
        start = 0 if city else 3 * RATE
        section = slice(start, start + 9 * RATE)
        x = x[section] * .12
        x += read(1)[section] * (.09 if city else .112) * (1 if city else 1.22)
        bird = read(2)
        at = int((4.3 if city else 3.2) * RATE)
        x[at:at + len(bird)] += bird * (.065 if city else .039)
        if city:
            truck = read(3)
            x[RATE:RATE + len(truck)] += truck * .19
        y = level(blend(x, .4) / .14, -31 if city else -33)
    elif number == 5:
        y = level(blend(tone(x[:int(RATE * 3.18)], -1.2, 85, 2500), .32), -30)
    elif number in (6, 10):
        a, b, shift, db = (.055, .758, -4.2, -32) if number == 6 else (.313, .77, -6.2, -30)
        y = level(blend(tone(x[int(a * RATE):int(b * RATE)], shift, 62, 920), .084), db)
    elif number in (7, 9):
        params = (.017, .094, 2, 7800, 210) if number == 7 else (.013, .084 * 1.24, -5.5, 7800, 150)
        hit, peak = clean.hit(x, *params)
        y = level(np.pad(hit, (1100 - peak, 2900)), -25 if number == 7 else -23)
    else:
        raise ValueError(number)
    return np.round(y * 32767).astype("int16")


def verify():
    recipes = json.loads((BANK / "recipes.json").read_text(encoding="utf-8"))
    assert set(recipes) == {f"PP_{i:02}" for i in range(1, 11)}
    for name, recipe in recipes.items():
        wav = BANK / (name + ".wav")
        for path, digest in {**recipe["sources"], wav: recipe["sha256"]}.items():
            assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path
        data, rate = sf.read(wav, dtype="int16")
        assert rate == RATE and len(data) == recipe["samples"] and data.ndim == 1, name
        expected = render(int(name[3:]), [ROOT / p for p in recipe["sources"]])
        np.testing.assert_array_equal(expected, data, err_msg=name)
        print(name, "PASS", len(data))


if __name__ == "__main__":
    verify()
