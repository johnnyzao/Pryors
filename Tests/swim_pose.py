"""Run with python -B Tools/RunTest.py -n 1 -- Tests/swim_pose.py."""
import os
from pathlib import Path
import subprocess
import tempfile
import winreg

from pryors_editor import ROOT, run_game


def main():
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise SystemExit("Use Tools/RunTest.py -n 1 -- Tests/swim_pose.py")
    engine = os.environ.get("UE_ROOT")
    if not engine:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EpicGames\Unreal Engine\5.9") as key:
            engine = winreg.QueryValueEx(key, "InstalledDirectory")[0]
    folder = Path(tempfile.mkdtemp(prefix="swim-pose-", dir=ROOT / "output"))
    print(folder, flush=True)
    log = folder / "test.log"
    case = "Pryors.Animation.SurfaceSwim"
    args = [str(Path(engine) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
            str(ROOT / "Pryors.uproject"), "/Game/Pryors/Maps/Menu", "-game",
            "-RenderOffscreen", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-unattended", "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding", "-NoAnalytics",
            "-NoSteam", "-Multiprocess", "-NoSaveConfig", "-NoMCP", "-NoCrashDialog",
            f"-abslog={log}", f"-UserDir={folder / 'user'}", "-SwimSurface=180",
            "-PryorsSwimTest", f"-SwimShots={folder}", f"-ExecCmds=Automation RunTests {case}",
            "-TestExit=Automation Test Queue Empty"]
    with (folder / "console.log").open("wb") as stream:
        result = run_game(args, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=360)
    lines = log.read_text(errors="replace").splitlines()
    errors = ("Result={Fail}", "Fatal error:", "Ensure condition failed", "Swim: invalid",
              "LogAutomationController: Error")
    if result.returncode or any(e in line for line in lines for e in errors):
        raise SystemExit(f"Unreal failed, inspect {log}")
    if not any(case in line and "Result={Success}" in line for line in lines):
        raise SystemExit(f"No successful swim test in {log}")
    for who in ("raven", "hush"):
        for step in range(60, 480, 20):
            for view in ("side", "back"):
                image = folder / f"{who}-{step:03}-{view}.png"
                if not image.exists() or image.stat().st_size < 1024:
                    raise SystemExit(f"Missing capture {image}")
    print("PASS both bodies, 84 captures", folder)


if __name__ == "__main__":
    main()
