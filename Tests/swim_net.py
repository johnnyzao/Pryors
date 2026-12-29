"""Dedicated TestZone, rendered owner and observer. Use Tools/RunTest.py -n 3 -- Tests/swim_net.py."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time

from pryors_editor import ROOT, launch_game
from pryors_output import capture_directory


def check(folder, solo=False):
    results = {}
    for name in (("SwimA",) if solo else ("server", "SwimA", "SwimB")):
        path = folder / (name + ".log")
        log = path.read_text(errors="replace") if path.exists() else ""
        if any(s in log for s in ("SWIM_NET FAIL", "Fatal error", "Ensure condition failed", "Assertion failed",
                                  "Swim: invalid or missing motion bank")):
            raise RuntimeError(f"Peer failed, inspect {path}")
        role = {"server": "server", "SwimA": "owner", "SwimB": "observer"}[name]
        if f"SWIM_NET PASS role={role} " not in log:
            continue
        # All peers run on this host. Compare log UTC, independent of game clock smoothing.
        edges = re.findall(rf"^\[([\d.\-:]+)\].*?SWIM_NET edge role={role} wet=([01])", log, re.M)
        if [item[1] for item in edges] != ["1", "0"]:
            raise RuntimeError(f"Unexpected water transitions in {path} {edges}")
        if name != "server":
            shots = [folder / f"{role}-{step}.png" for step in ("stroke", "idle", "land")]
            if any(not shot.is_file() or shot.stat().st_size < 24 for shot in shots):
                continue
            if any(shot.read_bytes()[-8:-4] != b"IEND" for shot in shots):
                continue
        results[role] = [datetime.strptime(item[0], "%Y.%m.%d-%H.%M.%S:%f") for item in edges]
    if len(results) != (1 if solo else 3):
        return False
    for times in zip(*results.values()):
        if (max(times)-min(times)).total_seconds() > .6:
            raise RuntimeError(f"Water event spread exceeds 600 ms {results}")
    print("PASS swim entry and exit on all peers", results, flush=True)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="output")
    parser.add_argument("--port", type=int, default=18761)
    parser.add_argument("--lag", type=int, default=0)
    parser.add_argument("--city", choices=["PortoGaia", "Marina"])
    parser.add_argument("--body", choices=["Raven", "Hush"], default="Raven")
    parser.add_argument("--solo", action="store_true")
    parser.add_argument("--shore", action="store_true")
    options = parser.parse_args()
    if options.shore and not options.city:
        parser.error("--shore requires --city")
    if not os.environ.get("PRYORS_IN_QUEUE"):
        parser.error("Use Tools/RunTest.py with -n 1 for solo or -n 3 for multiplayer")
    if options.solo and not options.city:
        parser.error("--solo requires --city")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", options.port))
    parent = capture_directory(options.out)
    parent.mkdir(exist_ok=True, parents=True)
    prefix = f"swim-net-{options.city or 'TestZone'}-{options.body}-{'solo' if options.solo else 'multi'}-"
    if options.shore:
        prefix += "shore-"
    folder = Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    print(folder, flush=True)
    exe = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9")) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    peers = []

    def launch(name, url, *flags):
        args = [str(exe), str(ROOT / "Pryors.uproject"), url, *flags, "-PryorsSwimNet",
                "-NoBots", "-NoSound", "-nosplash", "-nop4", "-NoLiveCoding", "-unattended", "-NoMCP",
                "-NoSteam", "-NoAnalytics", "-NoCrashDialog", "-forcelogflush", "-multiprocess", "-NoSaveConfig",
                "-NoAssetRegistryCacheWrite", "-NoPryorsBooking", "-ExecCmds=t.MaxFPS 60", f"-UserDir={folder / name}",
                f"-abslog={folder / name}.log"]
        if options.shore:
            args.append("-SwimShore")
        if options.city:
            args += ["-SwimCity", "-StreetPick", f"-StreetSex={int(options.body == 'Raven')}"]
            if options.body == "Raven":
                args.append("-SwimRaven")
        else:
            args.append("-SwimSurface=5180")
        if options.lag:
            args.append(f"-PktLag={options.lag}")
        peers.append(launch_game(args, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT))

    def wait(predicate):
        limit = time.monotonic()+300
        while not predicate():
            if any(peer.poll() is not None for peer in peers) or time.monotonic() > limit:
                raise RuntimeError(f"Timeout or peer exit, inspect {folder}")
            time.sleep(.5)

    try:
        url = f"/Game/Pryors/Maps/{options.city}?Admin?Profile=1" if options.city else "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit"
        render = ["-game", "-RenderOffscreen", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
                  "-windowed", "-ResX=960", "-ResY=540"]
        if options.solo:
            launch("SwimA", url, *render)
            wait(lambda: check(folder, True))
            return
        launch("server", url, "-server",
               "-NullRHI", f"-port={options.port}", "-MULTIHOME=127.0.0.1")
        server = folder / "server.log"
        wait(lambda: server.exists() and f"listening on port {options.port}" in server.read_text(errors="replace"))
        for name in ("SwimB", "SwimA"):
            launch(name, f"127.0.0.1:{options.port}?Profile=1?PryorsName={name}?Name={name}?Kit",
                   *render)
        wait(lambda: check(folder))
    finally:
        for peer in reversed(peers):
            if peer.poll() is None:
                peer.terminate()
                peer.wait(timeout=20)


if __name__ == "__main__":
    main()
