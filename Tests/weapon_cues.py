"""Run via python Tools/RunTest.py -n 1 -- Tests/weapon_cues.py output/<run>.

Every weapon fires its last round into the floor and then pulls the trigger on the empty chamber, over both
shoulders. Checks the shot, the dry fire, the weapon swap and the impact that the audio device received.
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
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-UseFixedTimeStep", "-FPS=60",
                  "-PryorsPoseMotionTest", "-PoseShells", "-WeaponCuesTest", "-PryorsSoundTrace",
                  "-forcelogflush", f"-abslog={out / 'run.log'}", f"-UserDir={out / 'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=600, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "PRYORS_TEST PASS shell_reload" in log and "Ensure condition failed" not in log
# Shot gain of each design in PryorsWeaponDesigns.h.
gains = dict(re.findall(r'Weapon_(\w+)_Shot"\),([\d.]+)f', (root / "Source/Pryors/Gameplay/Equipment/PryorsWeaponDesigns.h").read_text(encoding="utf-8-sig")))
owner_trim = dict(PX9S=1.10, R880=.92, AWX=.72, MX7=1.30, VX9=1.25, T45=1.14, G200=.95)
parts = re.split(r"CUE_CASE (\w+) design=\d+", log)[1:]
assert len(gains) == 13 and len(parts) == 52, (len(gains), parts[::2])
failures = []
for weapon, data in zip(parts[::2], parts[1::2]):
    heard = [(path, float(gain)) for path, gain in re.findall(r"SOUND_TRACE cue=\S+/(\w+)\.\w+ spatial=\d gain=([.\d]+)", data)]
    names = [name for name, _ in heard]
    shots = [(name, gain) for name, gain in heard if re.fullmatch(r"Weapon_\w+_(Shot|Empty)|Lambda0_shot\w*", name)]
    wanted = [(f"Weapon_{weapon}_Shot", 1.05 * float(gains[weapon]) * owner_trim.get(weapon, 1.)), (f"Weapon_{weapon}_Empty", .9)]
    impacts = re.findall(r"cue=\S+/Materials11/(\w+)\.", data)
    swap = [name for name in names if name.startswith("Swap_Key_")]
    ok = [n for n, _ in shots] == [n for n, _ in wanted] and all(abs(a[1] - b[1]) < .002 for a, b in zip(shots, wanted)) and impacts and swap
    print("PASS" if ok else "FAIL", weapon, shots, "swap", swap, "impact", impacts, flush=True)
    if not ok:
        failures.append(weapon)
missing = [line for line in log.splitlines() if re.search(r"(Failed to (find|load)|Can't find file|does not exist)", line)
           and re.search(r"Weapons/|Audio/", line)]
print("missing resources", missing)
if failures or missing:
    raise SystemExit("FAIL weapon cues")
print("PASS shot, dry fire, swap and impact of 13 weapons, both shoulders")
