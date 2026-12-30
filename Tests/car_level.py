"""Run via python Tools/RunTest.py -n 1 -- Tests/car_level.py output/<run> [--model 11] [--outside].

What the driver really hears, recorded from the output of the game: own shots, ignition, idle and full throttle.
The engine has to stay well under a shot. --outside records the level of the street from the same seat, to compare.
"""
import argparse
import datetime as dt
import os
from pathlib import Path
import re
import subprocess
import wave

import numpy as np
from scipy import signal

from pryors_editor import run_game

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--model", type=int, default=11)
parser.add_argument("--outside", action="store_true")
parser.add_argument("--read", action="store_true")
args = parser.parse_args()
out = args.folder.resolve()
assert out.is_relative_to(root / "output")
if not args.read:
    assert os.getenv("PRYORS_IN_QUEUE")
    out.mkdir(parents=True)
    editor = Path(os.getenv("UE_ROOT") or "E:/EpicGames/UE_5.9") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    with (out / "stdout.log").open("wb") as stream:
        run_game([str(editor), str(root / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit",
                  "-game", "-unattended", "-AudioMixer", "-NoMCP", "-NoLiveCoding", "-NoSteam", "-NoAnalytics",
                  "-NoSaveConfig", "-nosplash", "-nop4", "-multiprocess", "-NoBots", "-NoPryorsFicha",
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-CarLevelTest", f"-CarLevelModel={args.model}",
                  *(["-CarLevelOutside"] if args.outside else []), "-PryorsSliceTest", f"-PryorsAudioProbe={out}",
                  "-PryorsAudioProbeVolume=100", "-forcelogflush", f"-abslog={out / 'run.log'}", f"-UserDir={out / 'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=300, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "Ensure condition failed" not in log and "driver=1" in log
with wave.open(str(out / "PryorsAudioProbe.wav")) as clip:
    rate = clip.getframerate()
    data = np.frombuffer(clip.readframes(clip.getnframes()), "<i2").reshape(-1, clip.getnchannels())[:, :2] / 32768
assert rate == 48000


def at(text):
    return [dt.datetime.strptime(stamp, "%Y.%m.%d-%H.%M.%S:%f") for stamp in
            re.findall(r"\[([\d.:-]+)\]\[ *\d+\][^\n]*" + text, log)]


# The last sample is close to the moment the recording was saved. The three shots correct the rest.
end = at("PRYORS_AUDIO_PROBE done")[0]
heard = signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], signal.lfilter(
    [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], data, axis=0), axis=0)
power = (heard ** 2).sum(1)

steps = 10 * np.log10(np.add.reduceat(power, np.arange(0, len(power) // 2400 * 2400, 2400)) / 2400 + 1e-5)
shots = [len(steps) - (end - m).total_seconds() * 20 for m in at("CAR_LEVEL shot")]


def rise(lag):
    marks = [round(s) + lag for s in shots]
    return sum(max(steps[m:m + 3]) - max(steps[m - 6:m - 1]) for m in marks) if min(marks) > 6 else -1e9


lag = max(range(-80, 81), key=rise)
assert rise(lag) > 24, "The shots were not found in the recording"


def level(moment, start, stop, shortest=None):
    zero = len(power) - round((end - moment).total_seconds() * rate) + lag * 2400
    part = power[max(0, zero + round(start * rate)):zero + round(stop * rate)]
    if shortest:
        total = np.cumsum(np.r_[0, part])
        size = round(shortest * rate)
        return -.7 + 10 * np.log10((total[size:] - total[:-size]).max() / size + 1e-12)
    return -.7 + 10 * np.log10(part.mean() + 1e-12)


shot = np.median([level(m, -.2, .7, .1) for m in at("CAR_LEVEL shot")])
enter, gas = at("CAR_LEVEL enter")[0], at("CAR_LEVEL gas")[0]
# The car settles on its springs during the first moments.
# Between the end of the ignition and the throttle nothing is quieter than the idle.
start, idle = level(enter, .8, 3, .4), min(level(gas, -5 + n / 4, -4 + n / 4) for n in range(16))
full = np.median([level(gas, 3 + n, 4 + n) for n in range(8)])
print(f"lag {lag / 20:.2f} s")
print(f"shot {shot:.1f}  ignition {start:.1f}  idle {idle:.1f}  throttle {full:.1f} LUFS")
print(f"under the shot: ignition {shot - start:.1f}  idle {shot - idle:.1f}  throttle {shot - full:.1f} dB")
print("\n".join(re.findall(r"CAR_LEVEL (now=.*)", log)[::6]))
if not args.outside:
    assert shot - full > 16 and shot - idle > 27, "The engine is too loud from the seat"
    print("PASS car level")
