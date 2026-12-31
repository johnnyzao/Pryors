"""Run via python Tools/RunTest.py -n 1 -- Tests/brick_passages.py."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game

out = Path(tempfile.mkdtemp(prefix="brick-passages-", dir=ROOT / "output"))
print(out, flush=True)
save = out / "user/Saved/SaveGames/Base-v1.txt"
save.parent.mkdir(parents=True)
save.write_text("120000,3,0,2,0,0,0,0,0,0,0,4,0,0", encoding="ascii")
engine = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
log = out / "run.log"
job = launch_game([
    str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(ROOT / "Pryors.uproject"),
    "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode",
    "-game", "-NullRHI", "-unattended", "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding",
    "-NoAnalytics", "-NoSteam", "-NoSaveConfig", "-multiprocess", "-NoAssetRegistryCacheWrite",
    "-BrickTest", "-ExecCmds=Pryors.TestBrick", "-SecondsToRun=45",
    "-ini:GameUserSettings:[Pryors.MatchSettings]:Home=5",
    f"-UserDir={out / 'user'}", f"-abslog={log}",
], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
try:
    job.wait(timeout=150)
finally:
    if job.poll() is None:
        job.kill()
report = log.read_text(encoding="utf-8", errors="replace")
rows = re.findall(r"BRICK .*", report)
print("\n".join(rows))
if (job.returncode or "BRICK total=20 doors=8 errors=0" not in rows or
        sum("leaf=1" in row for row in rows) != 8 or sum("gate=1" in row for row in rows) != 3 or
        re.search(r"Ensure condition failed|Fatal error", report)):
    raise SystemExit("Brick passage regression failed")

