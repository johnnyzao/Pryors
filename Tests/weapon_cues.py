"""Run via python Tools/RunTest.py -n 1 -- Tests/weapon_cues.py output/<run>.

Every weapon fires its last round into the floor and then pulls the trigger on the empty chamber, over both
shoulders, and walks away from the empty case. Checks the shot, the dry fire, the weapon swap and the impact that the audio device received,
and that the case stays where it fell and gets quieter with every step.
"""
import argparse
import os
from pathlib import Path
import re
import subprocess

from pryors_editor import run_game
from test_weapon_bank import weapon_bank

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
                  "-PryorsPoseMotionTest", "-PoseShells", "-WeaponCuesTest", "-CuesWalk", "-PryorsSoundTrace",
                  "-forcelogflush", f"-abslog={out / 'run.log'}", f"-UserDir={out / 'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=600, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "PRYORS_TEST PASS shell_reload" in log and "Ensure condition failed" not in log
gains = {weapon: levels for weapon, (takes, levels) in weapon_bank().items()}
parts = re.split(r"CUE_CASE (\w+) design=\d+", log)[1:]
assert len(gains) == 13 and len(parts) == 52, (len(gains), parts[::2])
failures = []
furthest = 0
for weapon, data in zip(parts[::2], parts[1::2]):
    heard = [(path, float(gain)) for path, gain in re.findall(r"SOUND_TRACE cue=\S+/(\w+)\.\w+ spatial=\d gain=([.\d]+)", data)]
    names = [name for name, _ in heard]
    # The last round carries its metal layer. Then the empty chamber.
    shots = [(name.rsplit("_", 1)[0], gain) for name, gain in heard
             if re.fullmatch(r"Weapon_\w+_(Shot|Silenced|Last|Dry)_\d|Weapon_\w+_(Shot|Empty)|Lambda0_shot\w*", name)]
    wanted = [(f"Weapon_{weapon}_{cue}", gains[weapon][cue]) for cue in ("Shot", "Last", "Dry")]
    cases = [gain for name, gain in heard if re.fullmatch(rf"Weapon_{weapon}_Case_\d", name)]
    impacts = re.findall(r"cue=\S+/Materials11/(\w+)\.", data)
    swap = [name for name in names if name.startswith("Swap_Key_")]
    ok = [n for n, _ in shots] == [n for n, _ in wanted] and all(abs(a[1] - b[1]) < .002 for a, b in zip(shots, wanted)) and impacts and swap
    # A case is heard where it fell, never in the middle of the head.
    placed = re.findall(rf"SOUND_TRACE cue=\S+/Weapon_{weapon}_Case_\d\.\w+ spatial=(\d)", data)
    ok = ok and all(flag == "1" for flag in placed)
    # The R-38 keeps its cases until the reload.
    ok = ok and len(cases) == (weapon != "R38") and all(abs(gain - gains[weapon]["Case"]) < .002 for gain in cases)
    path = [(float(metres), float(level)) for metres, level in
            re.findall(rf"CASE_LEVEL {weapon} metres=([.\d]+) level=([.\d]+)", data)]
    if weapon != "R38":
        near, far = min(path), max(path)
        # Full while the player stands, up to 4 m from the camera. Then 40 dB down over the next 14 m.
        ok = ok and near[1] > .99 and far[0] > 4.1 and far[1] < near[1]
        ok = ok and all(abs(level - 10 ** (-max(metres - 4, 0) / 7)) < .003 for metres, level in path)
        furthest = max(furthest, far[0])
        print("  case", weapon, "near %.1f m %.2f" % near, "far %.1f m %.2f" % far)
    print("PASS" if ok else "FAIL", weapon, shots, "swap", swap, "impact", impacts, "case", cases, flush=True)
    if not ok:
        failures.append(weapon)
missing = [line for line in log.splitlines() if re.search(r"(Failed to (find|load)|Can't find file|does not exist)", line)
           and re.search(r"Weapons/|Audio/", line)]
print("missing resources", missing)
if failures or missing or furthest < 5:
    raise SystemExit("FAIL weapon cues")
print("PASS shot, dry fire, swap and impact of 13 weapons, both shoulders")
