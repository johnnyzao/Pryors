"""Run via python Tools/RunTest.py -n 1 -- Tests/sound_distance.py output/<run>. --crash flies the helicopter into a wall instead.

Smoke, gas, gates and doors keep their level beside the player and lose it as the player walks away, while they still
ring. The player's own impacts are a little lower far away. A broken helicopter is not heard across the map.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess

from pryors_editor import run_game

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--crash", action="store_true")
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
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-PryorsSoundTrace", "-PryorsPanelProbe",
                  *(["-TestHelicopter", "-FlightCrash"] if args.crash else ["-SoundDistanceTest"]),
                  "-forcelogflush", f"-abslog={out / 'run.log'}", f"-UserDir={out / 'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=300, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "Ensure condition failed" not in log
traced = {cue: (float(near), float(reach)) for cue, near, reach in
          re.findall(r"SOUND_TRACE cue=\S+/(\w+)\.\w+ .*?near=(-?\d+) reach=(-?\d+)", log)}
failures = []


def check(name, ok, detail):
    print("PASS" if ok else "FAIL", name, detail)
    if not ok:
        failures.append(name)


if args.crash:
    assert "FLIGHT_TEST PASS" in log, re.findall(r"FLIGHT_TEST.*", log)[-3:]
    # The rotor is full within 15 m and gone at 155 m. Knocks carry as far as those of a car.
    check("wreck", traced.get("GT_Wreck") == (1500, 15500), traced.get("GT_Wreck"))
    check("crash", traced.get("GT_Crash") == (1500, 4500), traced.get("GT_Crash"))
else:
    assert "SOUND_DISTANCE done" in log
    levels = {}
    for name, metres, level, offset in re.findall(r"SOUND_FADE (\w+) metres=(\d+) level=([-.\d]+) offset=(\d+)", log):
        levels.setdefault(name, {})[int(metres)] = float(level)
        check(f"{name} place", int(offset) < 30, offset) if metres == "1" else None
    # Volume beside the player, metres where the fall starts, metres of silence.
    for name, full, near, reach in (("Mist", 1, 0, 50), ("Kelp", 1, 0, 50), ("Gate", .14, 6, 60), ("Garage", .14, 5, 35)):
        heard = levels.get(name, {})
        wanted = {m: full * max(0, 1 - max(0, m - near) / (reach - near)) ** 2 for m in heard}
        check(name, len(heard) == 10 and all(abs(heard[m] - wanted[m]) < .002 for m in heard), heard)
    check("Door", traced.get("Door_Open") == (400, 2000), traced.get("Door_Open"))
    own = [float(level) for level in re.findall(r"PRYORS_PANEL_AUDIO \w+ level=([.\d]+)", log)]
    check("own impacts", len(own) == 3 and own[0] == 1 and .6 < own[1] < .9 and .4 < own[2] < .5, own)
if failures:
    raise SystemExit("FAIL sound distance")
print("PASS sound distance")
