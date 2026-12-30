"""Run via Tools/RunTest.py -n 1. Capture the ordinary third-person interaction view."""
from porto_loot import DLL, EXE, PROJECT, ROOT
import hashlib
import os
import re
import subprocess
import tempfile
import time
from pryors_editor import launch_game
from pathlib import Path


def run():
    assert os.getenv("PRYORS_IN_QUEUE")
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="porto-interiors-", dir=output))
    print(folder, flush=True)
    (folder / "module.sha256").write_text(hashlib.sha256(DLL.read_bytes()).hexdigest())
    log = folder / "walk.log"
    args = [EXE, PROJECT, "/Game/Pryors/Maps/PortoGaia?Profile=0", "-game",
            "-NoLiveCoding", "-NoSteam", "-NoSound", "-unattended", "-NoMCP",
            "-nop4", "-NoSaveOnExit", "-nosplash", "-NoAnalytics", "-RenderOffscreen",
            "-ResX=1280", "-ResY=720", "-windowed", "-forceflush", "-ExecCmds=t.MaxFPS 30",
            f"-abslog={log}", f"-UserDir={folder}/user", f"-PryorsPortoLootShots={folder}"]
    p = launch_game(args, allow_copy=True, cwd=PROJECT.parent, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic() + 480
        while time.monotonic() < deadline and p.poll() is None:
            if log.exists():
                source = log.read_text("utf8", errors="replace")
                result = re.search(r"PORTO_LOOT visits=(\d+) reachable_sites=(\d+)", source)
                if result:
                    print(result.group(), flush=True)
                    names = set(re.findall(r"PORTO_LOOT visited=(\w+)", source))
                    missing = names - {p.stem for p in folder.glob("*.png")}
                    assert not missing, missing
                    assert len(names) == int(result[1]) == int(result[2]) == 35
                    return
            time.sleep(2)
        raise RuntimeError(f"No walk result in {log}")
    finally:
        if p.poll() is None:
            p.terminate()
        p.wait()


if __name__ == "__main__":
    run()
