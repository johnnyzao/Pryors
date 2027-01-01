"""Run with python -B Tools/RunTest.py -n 1 -- python -B Tests/porto_key_trip.py."""
import os
from pathlib import Path
import subprocess
import tempfile

from pryors_editor import run_game

ROOT = Path(__file__).resolve().parents[1]
CASES = ("Pryors.Home.Store", "Pryors.Home.KeyRack", "Pryors.Home.Box", "Pryors.Plantation.Basement",
         "Pryors.City.CredentialCargo", "Pryors.City.River",
         "Pryors.City.CarriedKeys", "Pryors.City.PortoCatalogue")


def main():
    if not os.getenv("PRYORS_IN_QUEUE"):
        raise SystemExit("Use Tools/RunTest.py with one editor slot")
    engine = Path(os.getenv("UE_ROOT", "E:/EpicGames/UE_5.9"))
    out = Path(tempfile.mkdtemp(prefix="porto-key-trip-", dir=ROOT / "output"))
    log = out / "trip.log"
    print(log, flush=True)
    cmd = [str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(ROOT / "Pryors.uproject"),
           "/Game/Pryors/Maps/Menu", "-game", "-NullRHI", "-unattended", "-nosplash", "-nop4",
           "-NoSound", "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-Multiprocess",
           f"-abslog={log}", f"-UserDir={out / 'user'}", f"-SCProfile={out / 'wallet'}",
           "-ExecCmds=Automation RunTests " + "+".join(CASES), "-TestExit=Automation Test Queue Empty"]
    with (out / "console.log").open("wb") as stream:
        result = run_game(cmd, cwd=ROOT, timeout=360, stdout=stream, stderr=subprocess.STDOUT)
    lines = log.read_text("utf8", errors="replace").splitlines()
    for line in lines:
        if "Test Completed." in line or "LogAutomationController: Error" in line:
            print(line)
    assert result.returncode == 0 and not any("Result={Fail}" in line for line in lines)
    for case in CASES:
        assert any(case in line and "Result={Success}" in line for line in lines), case


if __name__ == "__main__":
    main()
