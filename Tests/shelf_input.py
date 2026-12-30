"""Use python -B Tools/RunTest.py -n 1 -- Tests/shelf_input.py."""
import hashlib
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

from pryors_editor import launch_game


ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get("UE_ROOT") or "E:/EpicGames/UE_5.9")
EXE = ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
MODULE = ROOT / "Binaries/Win64/UnrealEditor-Pryors.dll"


def check(scene, options):
    folder = Path(tempfile.mkdtemp(prefix=f"shelf-{scene}-", dir=ROOT / "output"))
    print(folder, flush=True)
    log = folder / "test.log"
    # The build queue briefly moves the previous module aside during a relink.
    for attempt in range(90):
        try:
            digest = hashlib.sha256(MODULE.read_bytes()).hexdigest()
            break
        except (FileNotFoundError, PermissionError):
            if attempt == 89:
                raise
            time.sleep(1)
    (folder / "module.sha256").write_text(digest)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    command = [
        EXE, ROOT / "Pryors.uproject", f"/Game/Pryors/Maps/{scene}{options}",
        "-game", "-NullRHI", "-unattended", "-nosplash", "-nop4", "-NoSound",
        "-NoLiveCoding", "-NoAnalytics", "-NoMCP", "-NoSteam", "-NoPryorsBooking",
        "-NoSaveOnExit", "-multiprocess", f"-port={port}", "-forceflush",
        "-ShelfInputTest", f"-abslog={log}", f"-UserDir={folder / 'user'}",
    ]
    process = launch_game(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            data = log.read_text(errors="replace") if log.exists() else ""
            if "SHELF_INPUT PASS" in data:
                print(*(line for line in data.splitlines() if "SHELF_INPUT" in line), sep="\n", flush=True)
                return
            if process.poll() is not None or any(marker in data for marker in (
                "SHELF_INPUT FAIL", "SHELF_INPUT no ", "Fatal error:", "Assertion failed:",
            )):
                break
            time.sleep(1)
        raise RuntimeError(f"Shelf pickup failed in {scene}. See {log}")
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait()


if __name__ == "__main__":
    assert os.getenv("PRYORS_IN_QUEUE")
    (ROOT / "output").mkdir(exist_ok=True)
    check("FFA", "?listen?Profile=1?Kit")
    check("PortoGaia", "?Profile=0")
    check("TestZone", "?Admin?Parque?Profile=1?Kit")
    check("Marina", "?Profile=0")
