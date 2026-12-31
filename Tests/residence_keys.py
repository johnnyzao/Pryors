"""Run with python Tools/RunTest.py -n 1 -- python Tests/residence_keys.py [home ...]."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game

import sys

failed = []
for home in (list(map(int, sys.argv[1:])) or range(6)):
    out = Path(tempfile.mkdtemp(prefix="resident-keys-", dir=ROOT / "output"))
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
        "-UseFixedTimeStep", "-FPS=30", "-ResidenceKeyTest", "-ExecCmds=Pryors.TestResidenceKeys", "-SecondsToRun=130",
        f"-ini:GameUserSettings:[Pryors.MatchSettings]:Home={home}",
        f"-UserDir={out / 'user'}", f"-abslog={log}",
    ], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.wait(timeout=190)
    finally:
        if job.poll() is None:
            job.kill()
    report = log.read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"RESIDENT .*", report)
    print("\n".join(rows), flush=True)
    total = sum("cycle=" in row for row in rows)
    if (job.returncode or not total or total % 4 or
            f"RESIDENT home={home} checked={total} errors=0" not in rows or
            re.search(r"Ensure condition failed|Fatal error|RESIDENT .*pass=0", report)):
        failed.append(home)
if failed:
    raise SystemExit(f"Residence key failures in {failed}")
