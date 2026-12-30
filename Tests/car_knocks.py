"""Run via python Tools/RunTest.py -n 1 -- Tests/car_knocks.py output/<run>.

Car doors, boots and crashes beside the player, recorded from the output of the game, against the own shot.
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
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-CarLevelTest", "-CarLevelKnocks",
                  "-PryorsSliceTest", f"-PryorsAudioProbe={out}",
                  "-PryorsAudioProbeVolume=100", "-forcelogflush", f"-abslog={out / 'run.log'}", f"-UserDir={out / 'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=300, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "Ensure condition failed" not in log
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
# How far under the shot each one belongs, as the player approved on 30 December 2026.
wanted = {"door_open": 20, "door_shut": 16, "boot_open": 24, "boot_shut": 19, "hauler_open": 24, "hauler_shut": 19,
          "goliath_open": 24, "goliath_shut": 19, "crash_light": 20, "crash_hard": 19}
# A busy machine drops pieces of the recording, so the clock of the log slips. The noises are two seconds apart:
# the ten loudest moments after the shots, at least a second from each other, are the ten noises in order.
order = re.findall(r"CAR_LEVEL knock (\w+)", log)
assert order == list(wanted), order
total = np.cumsum(np.r_[0, power])
loud = -.7 + 10 * np.log10((total[4800:] - total[:-4800])[::480] / 4800 + 1e-12)  # Every 10 ms, over 100 ms.
first = round((round(shots[-1]) + lag) * 2400 / 480) + 300
search, found = loud[first:].copy(), []
for _ in wanted:
    peak = int(search.argmax())
    found.append((peak, search[peak]))
    search[max(0, peak - 100):peak + 100] = -99
rest = search.max()
found.sort()
gaps = np.diff([peak for peak, _ in found]) / 100
assert rest < min(value for _, value in found) - 6 and gaps.min() > 1.1 and gaps.max() < 2.6, (rest, found)
wrong = []
for (name, under), (_, value) in zip(wanted.items(), found):
    got = shot - value
    print(f"{name:13} {got:5.1f} dB under the shot, wanted {under}")
    if abs(got - under) > 2:
        wrong.append(name)
assert not wrong, wrong
print("PASS car knocks")
