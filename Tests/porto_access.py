"""Run with python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_access.py"""
import hashlib
import json
import re
import socket
import subprocess
import time

from porto_loot import EXE, settings
from pryors_editor import launch_game


def run():
    options, folder = settings("porto-access-", description=__doc__)
    children = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    def start(role, url, *flags):
        args = [EXE, options.project, url, "-game", "-nullrhi", "-NoSound", "-NoLiveCoding",
                "-NoSteam", "-unattended", "-nop4", "-nosplash", "-NoAnalytics", "-NoMCP",
                "-NoSaveOnExit", "-forceflush", "-PryorsPortoRoutesCheck", "-FullHouses",
                f"-abslog={folder}/{role}.log", f"-UserDir={folder}/{role}", *flags]
        children[role] = launch_game(args, allow_copy=True, cwd=options.project.parent,
                                     creationflags=subprocess.CREATE_NO_WINDOW)

    def wait(role, marker):
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            for name, child in children.items():
                path = folder / f"{name}.log"
                if path.exists():
                    source = path.read_text("utf8", errors="replace")
                    failed = re.search(r"PORTO_ACCESS (?:FAIL|unavailable=|unreachable=|bad_count=).*", source)
                    if failed:
                        raise RuntimeError(f"{failed.group()} in {path}")
                    if role == name and marker in source:
                        print(marker, flush=True)
                        return source
                if child.poll() is not None:
                    raise RuntimeError(f"Exited while waiting for {marker} in {path}")
            time.sleep(.5)
        raise RuntimeError(f"Missing {marker} in {folder}/{role}.log")

    try:
        start("host", f"{options.level}?listen?Profile=0?PryorsName=KeyHost",
              f"-port={port}", "-MULTIHOME=127.0.0.1")
        wait("host", "PORTO_ACCESS inspected=60 physical=61 reachable=24 leads=6")
        start("guest", f"127.0.0.1:{port}?Profile=0?PryorsName=KeyGuest")
        wait("guest", "PORTO_ACCESS guest_directory=24")
        guest = wait("guest", "PORTO_ACCESS guest_open=1 retained=1 private_stock=1")
        host = wait("host", "PORTO_ACCESS PASS refused=1 cancelled=1 contested=1 opened=1 retained=1")
        assert "PORTO_ACCESS lock=" not in guest, "Client also stocked the route"
        locks = re.findall(r"PORTO_ACCESS lock=(\w+) host=(\w+) at=(.+?) stand=", host)
        assert len(locks) == len({row[0] for row in locks}) == len({row[2] for row in locks}) == 24
        route = ["R02", "W03"]
        assert re.findall(r"PORTO_ACCESS consumed=(\w+) acquired=(\w+)", host) == list(zip(route, route[1:]))
        binaries = options.project.parent / "Binaries/Win64"
        module = json.loads((binaries / "UnrealEditor.modules").read_bytes())["Modules"]["Pryors"]
        assert hashlib.sha256((binaries / module).read_bytes()).hexdigest() == (folder / "module.sha256").read_text()
        print("PASS 24 reachable locks, 60 designs, one spare, contested key and randomized furniture")
    finally:
        for child in children.values():
            if child.poll() is None:
                child.terminate()
            child.wait()


if __name__ == "__main__":
    run()
