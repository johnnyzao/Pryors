"""Solo Development flight regression, via Tools/RunTest.py -n 1 -- Tests/flight.py."""
from pathlib import Path
import os
import subprocess
import time
import sys
from pryors_editor import run_game

root = Path(__file__).resolve().parents[1]
if not os.environ.get("PRYORS_IN_QUEUE"):
    raise SystemExit("Use python Tools/RunTest.py -n 1 -- Tests/flight.py")
folder = root / "output" / f"flight-test-{time.time_ns()}"
folder.mkdir()
engine = Path(os.environ.get("UE_ROOT") or "E:/EpicGames/UE_5.9")
log = folder / "test.log"
command = [
    str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
    str(root / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0",
    "-game", "-TestHelicopter", "-NullRHI", "-unattended", "-nosplash", "-nop4", "-NoSound",
    "-NoLiveCoding", "-NoAnalytics", "-NoAssetRegistryCacheWrite", "-NoSourceControl",
    "-multiprocess", "-NoSaveConfig", "-NoSteam", "-NoCrashDialog", "-NoPryorsBooking",
    "-ExecCmds=t.MaxFPS 60", f"-abslog={log}"
]
print(folder, flush=True)
if "--crash" in sys.argv:
    command.append("-FlightCrash")
if "--fatal" in sys.argv:
    command.extend(["-FlightCrash", "-FlightFatal"])
if "--audio" in sys.argv:
    command.remove("-NoSound")
    command.extend(["-AudioMixer", "-LogCmds=LogAudio VeryVerbose,LogAudioMixer VeryVerbose"])
if "--render" in sys.argv:
    command.remove("-NullRHI")
    command.extend(["-RenderOffscreen", "-ResX=1280", "-ResY=720", "-windowed",
                    "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", f"-FlightShots={folder}"])
with (folder / "console.txt").open("wb") as stream:
    run = run_game(command, stdout=stream, stderr=subprocess.STDOUT, timeout=420,
                   creationflags=subprocess.CREATE_NO_WINDOW)
lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
for line in lines:
    if "FLIGHT_CONTACT" in line or "FLIGHT_DAMAGE" in line or "FLIGHT_PILOT" in line or "FLIGHT_HURT" in line or "FLIGHT_TEST" in line or "Fatal error" in line or "Assertion failed" in line or "HelicopterRotor" in line:
        print(line)
if run.returncode or not all(any(marker in line for line in lines) for marker in ("FLIGHT_CONTACT PASS", "FLIGHT_TEST PASS")):
    raise SystemExit(f"Flight failed ({run.returncode}). See {log}")
if "--render" in sys.argv and "--fatal" not in sys.argv and len(list(folder.glob("step*.png"))) != (5 if "--crash" in sys.argv else 4):
    raise SystemExit(f"Missing flight captures in {folder}")
