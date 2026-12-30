"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_loot.py"""
import hashlib
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "Pryors.uproject"
ENGINE = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
EXE = ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
DLL = PROJECT.parent / "Binaries/Win64/UnrealEditor-Pryors.dll"


def run():
    assert os.getenv("PRYORS_IN_QUEUE")
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="porto-loot-", dir=output))
    print(folder, flush=True)
    assert DLL.stat().st_mtime >= max(p.stat().st_mtime for p in (PROJECT.parent / "Source").rglob("PryorsPorto*Loot*"))
    (folder / "module.sha256").write_text(hashlib.sha256(DLL.read_bytes()).hexdigest())
    processes = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    def start(role, url, *extra):
        args = [EXE, PROJECT, url, "-game", "-nullrhi", "-NoSound", "-NoLiveCoding",
                "-NoSteam", "-unattended", "-nop4", "-nosplash", "-NoAnalytics",
                "-NoMCP", "-NoSaveOnExit", "-forceflush", "-PryorsPortoLootCheck",
                f"-abslog={folder}/{role}.log", f"-UserDir={folder}/{role}", *extra]
        processes.append(launch_game(args, allow_copy=True, cwd=PROJECT.parent, creationflags=subprocess.CREATE_NO_WINDOW))

    def wait(role, pattern):
        deadline = time.monotonic() + 300
        log = folder / f"{role}.log"
        while time.monotonic() < deadline:
            if log.exists():
                match = re.search(pattern, log.read_text("utf8", errors="replace"))
                if match:
                    print(match.group(), flush=True)
                    return match
            if any(p.poll() is not None for p in processes):
                break
            time.sleep(1)
        raise RuntimeError(f"Missing {pattern} in {log}")

    try:
        start("host", "/Game/Pryors/Maps/PortoGaia?listen?Profile=0?PryorsName=LootHost",
              f"-port={port}", "-MULTIHOME=127.0.0.1")
        coverage = wait("host", r"PORTO_LOOT covered=(\d+) sites=(\d+) supports=(\d+) actual=(\d+)")
        start("guest", f"127.0.0.1:{port}?Profile=0?PryorsName=LootGuest")
        pickup = wait("host", r"PORTO_LOOT pickup kind=(\d+) delta=1 empty=1 reachable=0")
        wait("guest", rf"PORTO_LOOT remote_removed kind={pickup[1]}\b")
        assert int(coverage[1]) == int(coverage[2]) == 35, "Incomplete interior coverage"
        assert int(coverage[3]) == int(coverage[4]) >= 35, "Missing pickup actors"
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait()


if __name__ == "__main__":
    run()
