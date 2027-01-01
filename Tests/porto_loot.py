"""Run through python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_loot.py [--landmarks]"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time

from pryors_editor import launch_game

from porto_loot_plan import LANDMARKS, MARKET, ORIGINAL, SPREAD, check_coverage, targets
from porto_loot_finds import check_draws
from porto_loot_keys import check_keys

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
EXE = ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
DEFAULT_LEVEL = "/Game/Pryors/Maps/PortoGaia"


def settings(prefix, network=False, description=None):
    parser = argparse.ArgumentParser(description=description or (__doc__ if network else
                                     "Run through python -B Tools/RunTest.py -n 1 -- python -B Tests/porto_loot_visit.py"))
    parser.add_argument("project", type=Path, nargs="?", default=ROOT / "Pryors.uproject")
    parser.add_argument("--map", dest="level", default=DEFAULT_LEVEL,
                        help="Unreal package path of the PortoGaia level to test")
    parser.add_argument("--full-houses", action="store_true", help="Disable the random bare heist fixture")
    parser.add_argument("--landmarks", action="store_true", help="Require all six landmark sites in this level")
    parser.add_argument("--spread", action="store_true",
                        help="Require all six landmarks, four market tables on two floors and full interior stock")
    if network:
        parser.add_argument("--site", help="Target a site or numbered table for the guest pickup, e.g. PortoStock10_2")
        parser.add_argument("--item", type=int, choices=[*range(169, 181), 187],
                            help="Force this landmark item on the unattended host and verify a guest transfer")
    args = parser.parse_args()
    if network and args.site and args.site not in LANDMARKS | ORIGINAL:
        code, _, number = args.site.rpartition("_")
        if code not in SPREAD | {MARKET} or not re.fullmatch(r"[2-9]|[1-9]\d+", number):
            parser.error("Choose an existing site or a numbered table at a multi-table landmark")
    if not re.fullmatch(r"/Game/(?:[A-Za-z0-9_]+/)*PortoGaia", args.level):
        parser.error("--map must be a /Game/.../PortoGaia package path")
    if not os.getenv("PRYORS_IN_QUEUE"):
        parser.error("Use Tools/RunTest.py with the required Unreal slots")
    args.project = args.project.resolve()
    level = args.project.parent / "Content" / (args.level.removeprefix("/Game/") + ".umap")
    if not level.is_file():
        parser.error(f"Missing level {level}")
    binaries = args.project.parent / "Binaries/Win64"
    module = json.loads((binaries / "UnrealEditor.modules").read_bytes())["Modules"]["Pryors"]
    dll = binaries / module
    sources = (args.project.parent / "Source").rglob("PryorsPorto*Loot*")
    assert dll.stat().st_mtime >= max(p.stat().st_mtime for p in sources), "Stale Development module"
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=prefix, dir=output))
    print(folder, flush=True)
    (folder / "module.sha256").write_text(hashlib.sha256(dll.read_bytes()).hexdigest())
    (folder / "level.txt").write_text(args.level)
    (folder / "level.sha256").write_text(hashlib.sha256(level.read_bytes()).hexdigest())
    return args, folder


def run():
    options, folder = settings("porto-loot-", network=True)
    processes = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    def start(role, url, *extra):
        args = [EXE, options.project, url, "-game", "-nullrhi", "-NoSound", "-NoLiveCoding",
                "-NoSteam", "-unattended", "-nop4", "-nosplash", "-NoAnalytics",
                "-NoMCP", "-NoSaveOnExit", "-forceflush", "-PryorsPortoLootCheck",
                f"-abslog={folder}/{role}.log", f"-UserDir={folder}/{role}", *extra]
        if options.full_houses:
            args.append("-FullHouses")
        processes.append(launch_game(args, allow_copy=True, cwd=options.project.parent, creationflags=subprocess.CREATE_NO_WINDOW))

    def wait(role, pattern):
        deadline = time.monotonic() + 300
        log = folder / f"{role}.log"
        peer = folder / ("guest.log" if role == "host" else "host.log")
        while time.monotonic() < deadline:
            if peer.exists():
                failed = re.search(r"PORTO_LOOT (?:no reachable target|probe failed).*",
                                   peer.read_text("utf8", errors="replace"))
                if failed:
                    raise RuntimeError(f"{failed.group()} in {peer}")
            if log.exists():
                source = log.read_text("utf8", errors="replace")
                if "PORTO_LOOT no reachable target" in source or "PORTO_LOOT probe failed" in source:
                    raise RuntimeError(f"Unreachable target or failed credential probe in {log}")
                match = re.search(pattern, source)
                if match:
                    print(match.group(), flush=True)
                    return match
            if any(p.poll() is not None for p in processes):
                break
            time.sleep(1)
        raise RuntimeError(f"Missing {pattern} in {log}")

    try:
        target = options.site or (None if options.item else MARKET if options.spread else "PortoStock05" if options.landmarks else None)
        flags = [f"-PryorsPortoLootSite={target}"] if target else []
        if options.item:
            flags.append(f"-PryorsPortoLootKind={options.item}")
        start("host", f"{options.level}?listen?Profile=0?PryorsName=LootHost",
              f"-port={port}", "-MULTIHOME=127.0.0.1", *flags)
        wait("host", r"PORTO_LOOT covered=\d+ sites=\d+ supports=\d+ actual=\d+")
        kind, item, site = wait("host", r"PORTO_LOOT reachable kind=(\d+) id=(\d+) site=(\w+)").groups()
        assert not target or target == site, site
        assert not options.item or options.item == int(kind), kind
        start("guest", f"127.0.0.1:{port}?Profile=0?PryorsName=LootGuest", f"-PryorsPortoLootId={item}")
        wait("guest", rf"PORTO_LOOT remote_request id={item} kind={kind}\b")
        wait("guest", rf"PORTO_LOOT remote_removed kind={kind} id={item}\b")
        wait("host", rf"PORTO_LOOT pickup kind={kind} delta=1 empty=1 reachable=0 id={item} host=0 guest=1\b")
        host = (folder / "host.log").read_text("utf8", errors="replace")
        guest = (folder / "guest.log").read_text("utf8", errors="replace")
        assert not re.search(r"PORTO_LOOT (?:covered|tables?|site|landmark|roll|placed|key|unlocked)=", guest), "Client stocked the world"
        expected = check_coverage(host, options.landmarks, options.spread)
        check_draws(host, expected & LANDMARKS)
        check_keys(host, guest, expected & LANDMARKS, int(kind))
        assert site in targets(host, expected)
        print(f"PASS {len(expected)} sites, one guest transfer at {site}, no duplicate")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait()


if __name__ == "__main__":
    run()
