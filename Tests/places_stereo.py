"""Run via python Tools/RunTest.py -n 1 -- Tests/places_stereo.py output/<run>."""
import argparse
import os
from pathlib import Path
import subprocess

import numpy as np
import soundfile as sf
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
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-PlacesStereo",
                  "-ExecCmds=Pryors.TestPlacesPhoneStereo", "-forcelogflush", f"-abslog={out/'run.log'}",
                  f"-UserDir={out/'user'}"], cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=420, check=True)

log = (out / "run.log").read_text(encoding="utf8", errors="replace")
assert "PLACES_PHONE_STEREO PASS" in log and "Ensure condition failed" not in log
for event in (5, 6, 10):
    data, rate = sf.read(out / "user" / "Saved" / f"PlacesPhone{event}.wav", always_2d=True)
    assert len(data) > rate * 4 and data.shape[1] >= 2
    # Ignore each move's leading and trailing ramp. Use the actual mixer recording length.
    blocks = np.array_split(data[:, :2], 5)
    rms = np.array([np.sqrt(np.mean(b[len(b)//3:4*len(b)//5]**2, axis=0)) for b in blocks])
    left, right, far, back, stopped = rms
    db = 20*np.log10(np.maximum(rms, 1.e-7))
    print(event, 'L/R dBFS at left, right, far, return, stopped:', db.round(1).tolist(), flush=True)
    assert left[0] > left[1]*1.4 and right[1] > right[0]*1.4 and back[0] > back[1]*1.4
    assert min(left[0], right[1], back[0]) > max(.0001, 3*max(far.max(), stopped.max()))
print('PASS moving listener, stereo direction, distance, return, stop')
