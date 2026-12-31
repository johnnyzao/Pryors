"""Run with python Tools/RunTest.py -n 1 -- python Tests/home_furnishings.py [home ...]."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game

import sys

failed = []
for home in (list(map(int, sys.argv[1:])) or range(6)):
    out = Path(tempfile.mkdtemp(prefix="home-furnishings-", dir=ROOT / "output"))
    print(out, flush=True)
    save = out / "user/Saved/SaveGames/Base-v1.txt"
    save.parent.mkdir(parents=True)
    save.write_text(f"120000,3,0,2,0,0,0,0,0,0,0,{min(home+1,5)},0,0", encoding="ascii")
    engine = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
    log = out / "run.log"
    job = launch_game([
        str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(ROOT / "Pryors.uproject"),
        "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode",
        "-game", "-NullRHI", "-unattended", "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding",
        "-NoAnalytics", "-NoSteam", "-NoSaveConfig", "-multiprocess", "-NoAssetRegistryCacheWrite",
        "-UseFixedTimeStep", "-FPS=30", "-FurnishingsTest", "-ExecCmds=Pryors.TestFurnishings", "-SecondsToRun=35",
        f"-ini:GameUserSettings:[Pryors.MatchSettings]:Home={home}",
        f"-UserDir={out / 'user'}", f"-abslog={log}",
    ], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.wait(timeout=190)
    finally:
        if job.poll() is None:
            job.kill()
    report = log.read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"FURNISHINGS .*", report)
    print("\n".join(rows), flush=True)
    checks = re.findall(r"RAID_INTERIOR .*", report)
    print("\n".join(checks), flush=True)
    if (len(checks) != 3 or any(not row.endswith("errors=0") for row in checks) or
            re.search(r"HOME_KITCHEN incomplete|KITCHEN_DRESSING loaded=0|DRESSING missing|HOME_SECRETS missing", report) or
            job.returncode or len(rows) != 9 or not rows[-1].endswith("covered=0 errors=0") or
            re.search(r"Ensure condition failed|Fatal error", report)):
        failed.append(home)
if failed:
    raise SystemExit(f"Furniture input failures in {failed}")
