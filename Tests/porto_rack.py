"""Use the private rack, restart Unreal, and take everything back.

Run with python -B Tools/RunTest.py -n 1 -- Tests/porto_rack.py
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game


HOME = "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode"
EDITOR = Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9")) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
ROUTE = (189, 199, 191, 205, 210)  # R02, B02, R04, B08, C05
GOODS = 212  # H01 takes two cells and must stay in the backpack


def visit(folder, probe, returning):
    dest = folder / ("return" if returning else "deposit")
    dest.mkdir()
    log = dest / "game.log"
    args = [str(EDITOR), str(ROOT / "Pryors.uproject"), HOME, "-game", "-unattended", "-NoSound",
            "-NoSteam", "-NoAnalytics", "-NoLiveCoding", "-NoSplash", "-NoCrashDialog", "-nop4",
            "-NoSaveConfig", "-NoAssetRegistryCacheWrite", "-multiprocess", "-RenderOffscreen",
            "-windowed", "-ResX=1536", "-ResY=864", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-PryorsKeyRackTest", f"-UserDir={folder / 'user'}", f"-PryorsBayProbe={probe}", f"-abslog={log}"]
    if returning:
        args.append("-RackReturn")
    job = launch_game(args, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.wait(timeout=300)
    except subprocess.TimeoutExpired:
        job.kill()
        job.wait()
        raise RuntimeError(f"Unreal timed out, see {log}")
    text = log.read_text(encoding="utf-8", errors="replace")
    print("\n".join(re.findall(r"PORTO_RACK .*", text)), flush=True)
    errors = re.findall(r".*(?:Ensure condition failed|Fatal error|Accessed None|PORTO_RACK FAIL).*", text)
    if job.returncode or errors or "PORTO_RACK RESULT PASS" not in text:
        raise RuntimeError(f"Unreal rack test failed in {log} ({job.returncode}) {errors[:5]}")
    for name in ("station.png", "inventory.png", "hooks.png"):
        if not (dest / name).is_file() or (dest / name).stat().st_size < 4096:
            raise RuntimeError(f"Missing rack evidence at {dest / name}")


def main():
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="porto-rack-", dir=output))
    print(f"Rack evidence in {folder}", flush=True)
    probe = folder / "rack.cmd"
    profile = folder / "rack.cmd.base"
    pack = "".join(f"2{kind:02X}{cell:02X}0000100000" for cell, kind in enumerate(ROUTE))
    pack += f"2{GOODS:02X}060000100000"
    profile.write_text("0,0,0,0,0,0,0,0,0,0,0,1,0,0," + pack, encoding="ascii")
    for returning in (False, True):
        visit(folder, probe, returning)


if __name__ == "__main__":
    main()
