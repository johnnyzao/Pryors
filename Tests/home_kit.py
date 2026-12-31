"""My Base has the weapons, screen, backpack and cars of the TestZone, and gives everything back after a trial raid.

    python Tools/RunTest.py -n 1 -- Tests/home_kit.py

Add --fourth-plan to check the purchased fourth house and its office panel.
Runs without a window on a profile of its own, seeded here. The photographs stay in output/home-kit.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pryors_editor import launch_game, ROOT

ed = str(Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9")) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
# Two sessions never share a folder: each one can name its own.
OUT = ROOT / "output" / os.environ.get("HOME_KIT_OUT", "home-kit")
HOME = "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    log = OUT / "run.log"
    # Money at home, to see that the visit never touches it.
    saved = OUT / "user/Saved/SaveGames/Base-v1.txt"
    saved.parent.mkdir(parents=True)
    # Seed the owned profile with the front door open, as expected by the door cycle.
    fourth = "--fourth-plan" in sys.argv
    saved.write_text(f"120000,3,0,2,0,0,0,0,0,0,0,{5 if fourth else 1},0,0,,,,,1", encoding="utf-8")
    job = launch_game([ed, str(ROOT / "Pryors.uproject"), HOME, "-game", "-unattended", "-NoSound", "-RenderOffscreen",
                       "-windowed", "-ResX=1280", "-ResY=720", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
                       "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoSplash", "-NoCrashDialog", "-nop4", "-multiprocess",
                       "-NoSaveConfig", "-NoAssetRegistryCacheWrite", "-HomeKitTest", *(["-FourthPlanTest"] if fourth else []), f"-HomeKitShots={OUT}/",
                       f"-UserDir={OUT / 'user'}", f"-abslog={log}"], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.wait(timeout=300)
    except subprocess.TimeoutExpired:
        job.kill()
        print("time ran out")
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    print("\n".join(re.findall(r"HOME_KIT .*", text)))
    errors = [line for line in text.splitlines() if re.search(r"Ensure condition failed|Fatal error|Accessed None", line)]
    print("\n".join(errors[:5]))
    return 0 if "HOME_KIT RESULT PASS" in text and not errors else 1


if __name__ == "__main__":
    sys.exit(main())
