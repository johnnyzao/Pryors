"""Exercise the Collector house in a fresh standalone TestZone session.

python -B Tools/RunTest.py -n 1 -- python -B Tests/testzone_valuables.py --development
Add --watchmaker to run the separate Watchmaker case regression instead.
"""
import hashlib
import re
import sys
import tempfile
from pathlib import Path

import heist_network as h


def run():
    # open_bay parses its shared command line at import time.
    watchmaker = "--watchmaker" in sys.argv
    if watchmaker:
        sys.argv.remove("--watchmaker")
    import open_bay as bay

    h.bay = bay
    parent = bay.args.capture or bay.OUTPUT
    parent.mkdir(parents=True, exist_ok=True)
    bay.folder = Path(tempfile.mkdtemp(prefix="testzone-valuables-", dir=parent))
    print("TestZone valuables", bay.folder, flush=True)
    flags = ["-WatchmakerValuables"] if watchmaker else []
    h.start_checked("zone", "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0", *flags,
                    "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
                    f"-ValuablesCapture={bay.folder.as_posix()}", render=True)
    game = bay.sessions["zone"]
    try:
        module = getattr(game, "pryors_module", bay.args.executable)
        with module.open("rb") as stream:
            fingerprint = hashlib.file_digest(stream, "sha256").hexdigest()
        print(module.name, fingerprint, flush=True)
        code = game.wait(timeout=600)
    finally:
        if game.poll() is None:
            game.terminate()
            game.wait(timeout=30)

    log = (bay.folder / "zone.log").read_text(encoding="utf-8-sig", errors="replace")
    events = [line for line in log.splitlines() if "PRYORS_VALUABLES " in line]
    print(*events, sep="\n", flush=True)
    h.check(code == 0 and "Fatal error:" not in log and "Ensure condition failed" not in log, "Unreal error", code)
    h.check(any("PRYORS_VALUABLES PASS " in line for line in events), "no successful valuables test", bay.folder)
    captures = ["case-full", "player-before", "player-after", "case-empty", "backpack"]
    if not watchmaker:
        steps = re.findall(r"PRYORS_VALUABLES slots=(\d+) picked=(\d+) first=(\d+) second=(\d+)", log)
        h.check([row[1] for row in steps] == ["0", "0", "1", "2"], "missing table visits", steps)
        h.check(len({(n, a, b) for n, _, a, b in steps}) == 1 and steps[0][2] != steps[0][3],
                "table count or item IDs changed", steps)
        placed = re.findall(r"PRYORS_VALUABLES placed=(\d+) id=(\d+) kind=(\d+) count=(\d+)", log)
        size = int(steps[0][0])
        h.check(sorted(int(row[0]) for row in placed) == list(range(size)) and
                len({row[1] for row in placed}) == size, "missing or duplicated table item", placed)
        h.check(re.findall(r"PRYORS_VALUABLES entrance=(\d) keys=(\d) closed=(\d)", log)
                == [("0", "0", "1"), ("1", "1", "1"), ("2", "1", "0")], "entrance sequence")
        h.check("COLLECTOR_MISSING" not in log and f"COLLECTOR_HOUSE furniture=30 surfaces={size}" in log,
                "incomplete house or furnishings")
        captures.extend(("street", "locked", "key", "open", "hall", "upstairs", "facade", "estate", "gallery",
                         "gold", "auction", "collection", "suite",
                         "table-before", "player-first", "table-first", "player-second", "table-both"))
    for name in captures:
        capture = bay.folder / f"{name}.png"
        with capture.open("rb") as stream:
            h.check(stream.read(8) == b"\x89PNG\r\n\x1a\n" and capture.stat().st_size > 1024, "invalid image", capture)
    print("PASS TestZone valuables", "Watchmaker" if watchmaker else "Collector", bay.folder, flush=True)


if __name__ == "__main__":
    run()
