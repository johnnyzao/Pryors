"""Run with python Tools/RunTest.py -n 1 -- python Tests/garage_check.py"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game


def check(home, output):
    folder = output / str(home)
    user = folder / "user"
    profile = user / "Saved/SaveGames/Base-v1.txt"
    profile.parent.mkdir(parents=True)
    profile.write_text("120000,3,0,2", encoding="utf-8")
    log = folder / "run.log"
    engine = Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9"))
    command = [
        str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
        str(ROOT / "Pryors.uproject"),
        "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode",
        "-game", "-NullRHI", "-unattended", "-NoSound", "-NoLiveCoding", "-NoAnalytics",
        "-NoSteam", "-NoSplash", "-NoCrashDialog", "-nop4", "-multiprocess",
        "-NoSaveConfig", "-NoAssetRegistryCacheWrite", f"-UserDir={user}", f"-abslog={log}",
        f"-ini:GameUserSettings:[Pryors.MatchSettings]:Home={home}",
        f"-GarageChoice={home}", "-ExecCmds=Pryors.TestGarages",
    ]
    job = launch_game(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    digest = hashlib.sha256(job.pryors_module.read_bytes()).hexdigest()
    (folder / "module.txt").write_text(digest, encoding="ascii")
    try:
        job.wait(timeout=240)
    except subprocess.TimeoutExpired:
        job.kill()
        job.wait()
        print(f"Home {home} timed out")
        return False
    content = log.read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"GARAGE .*", content)
    print(f"Home {home} {digest}")
    print("\n".join(rows))
    # The first yard has four clearance probes and no workshop or drive-in bay.
    expected = 4 if home == 0 else (0, 1, 1, 2, 2, 3)[home] * 12
    return (job.returncode == 0 and
            f"GARAGE RESULT home={home} passed={expected} total={expected}" in rows and
            not re.search(r"Ensure condition failed|Fatal error|Accessed None", content))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("homes", type=int, nargs="*", default=list(range(6)))
    args = parser.parse_args()
    if any(home not in range(6) for home in args.homes):
        parser.error("Choose homes 0 through 5")
    root = ROOT / "output/garage-check"
    root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(dir=root))
    print(output, flush=True)
    results = [check(home, output) for home in args.homes]
    raise SystemExit(0 if all(results) else 1)
