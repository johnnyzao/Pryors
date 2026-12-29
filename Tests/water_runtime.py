"""Run through Tools/RunTest.py -n 1. No visible game windows or level edits."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import time

from pryors_editor import launch_game
from pryors_output import OUTPUT

ROOT = OUTPUT.parent
ENGINE = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
EXE = ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"


def check(folder, city, location):
    log = folder / (city + ".log")
    probe = folder / (city + ".cmd")
    frame = probe.with_suffix(".cmd.png")
    args = [str(EXE), str(ROOT / "Pryors.uproject"), "/Game/Pryors/Maps/" + city,
            "-game", "-RenderOffscreen", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-ResX=1280", "-ResY=720", "-unattended", "-nosplash", "-nop4", "-NoSound",
            "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoMCP", "-NoCrashDialog",
            "-NoSaveConfig", "-multiprocess", "-forcelogflush", "-abslog=" + str(log),
            "-UserDir=" + str(folder / city), "-PryorsBayProbe=" + str(probe),
            "-ExecCmds=t.MaxFPS 30,Pryors.TestWater,BugItGo " + location]
    (folder / (city + ".txt")).write_text(subprocess.list2cmdline(args))
    with launch_game(args, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                     stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT) as proc:
        try:
            print(city, proc.pryors_module, hashlib.sha256(proc.pryors_module.read_bytes()).hexdigest(), flush=True)

            def wait(predicate, seconds):
                until = time.monotonic() + seconds
                while not predicate():
                    if proc.poll() is not None or time.monotonic() > until:
                        raise RuntimeError(f"Unreal exited or timed out. Inspect {log}")
                    time.sleep(.5)

            wait(lambda: log.exists() and "PRYORS_WATER_TEST " in log.read_text(errors="ignore"), 210)
            time.sleep(8)
            for i in range(2):
                probe.write_text(f"shot water{i}")
                wait(lambda: frame.exists() and frame.stat().st_size > 1000, 60)
                time.sleep(.6)
                frame.rename(folder / f"{city}-{i}.png")
            probe.write_text("quit now")
            if proc.wait(timeout=90):
                raise RuntimeError(f"Unreal shutdown failed. Inspect {log}")
        finally:
            if proc.poll() is None:
                proc.terminate()
    text = log.read_text(errors="ignore")
    markers = ("Failed to compile Material", "Default Material will be used", "missing usage flag",
               "Error:", "PRYORS_WATER_TEST FAIL")
    problems = [row for row in text.splitlines() if any(key in row for key in markers)
                and any(key in row for key in ("M_Water", "T_Shore", "PRYORS_WATER"))]
    if problems or "PRYORS_WATER_TEST PASS" not in text:
        raise RuntimeError(f"{city} water regression {problems}. Inspect {log}")
    print(city, "PASS", flush=True)


if __name__ == "__main__":
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise SystemExit("Use python -B Tools/RunTest.py -n 1 -- Tests/water_runtime.py")
    # The preceding queued import may still be saving in another test slot.
    deadline = time.monotonic() + 180
    while not (ROOT/"Content/Pryors/Environments/Water/M_Water.uasset").is_file():
        if time.monotonic() > deadline:
            raise SystemExit("Import Tools/import_water.py before the runtime test")
        time.sleep(2)
    folder = Path(tempfile.mkdtemp(prefix="water-play-", dir=OUTPUT))
    print(folder, flush=True)
    check(folder, "PortoGaia", "48400 -69400 300 -9 38 0")
    # Three metres inside the clear section of quay, looking across the inlet.
    check(folder, "Marina", "-31171 109454 525 -23 110 0")
