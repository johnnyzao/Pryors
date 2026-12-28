"""Verify physical loot on both purple house bookcases with a clean TestZone profile.

python -B Tools/RunTest.py -n 1 -- python -B Tests/house_camera.py --development
"""
import hashlib
import re
import subprocess
import tempfile
import time
from pathlib import Path

import open_bay as bay
from furniture_capture import capture_shot


def run():
    parent = bay.OUTPUT / "PurpleHouse" / "Checks"
    parent.mkdir(parents=True, exist_ok=True)
    bay.folder = Path(tempfile.mkdtemp(prefix="shelf-", dir=parent))
    print("TestZone shelf", bay.folder, flush=True)
    bay.start("zone", "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0",
              "-HeistTest", "-HouseCameraRoute", "-multiprocess", "-NoSaveConfig",
              "-NoAssetRegistryCacheWrite", "-ExecCmds=Pryors.TestHouseCamera,t.MaxFPS 35", render=True)
    process = bay.sessions["zone"]
    log = bay.folder / "zone.log"

    def wait(pattern, occurrence=1, seconds=45):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and process.poll() is None:
            data = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
            if re.search(r"HOUSE_CAMERA (?:mounted=0|taken=0|missing)|Fatal error:|Ensure condition failed", data):
                raise AssertionError(f"Unreal reported an error, see {log}")
            matches = list(re.finditer("HOUSE_CAMERA " + pattern, data))
            if len(matches) >= occurrence:
                match = matches[occurrence-1]
                print(match[0], flush=True)
                return match[1]
            time.sleep(.2)
        raise AssertionError(f"Missing event {occurrence} of {pattern} in {log}")

    def shot(name):
        capture_shot(bay.folder, "zone", bay.send, name)
        assert (bay.folder / f"{name}.png").stat().st_size > 1024, name

    try:
        module = getattr(process, "pryors_module", bay.args.executable)
        with module.open("rb") as stream:
            print(module.name, hashlib.file_digest(stream, "sha256").hexdigest(), flush=True)
        ids = set()
        for visit in (1, 2):
            if visit == 2:
                wait(r"second initial=([1-9]\d*)")
                time.sleep(1)
                shot("east-before-refill")
                bay.use("zone")
                time.sleep(5)
                # The real town refill requires leaving the shelf after emptying it.
                bay.send("zone", "testzone entrance")
            item = wait(r"mounted=1 id=(\d+)", visit, 240 if visit == 1 else 45)
            assert item not in ids, "A new shelf must get a fresh item id"
            ids.add(item)
            time.sleep(1.3)
            shot(f"bookcase-{visit}")
            bay.use("zone")
            assert wait(r"taken=1 id=(\d+) carried=1 visible=0", visit) == item
            shot(f"collected-{visit}")
        print("PASS Both cameras went from a rendered shelf to the backpack exactly once", flush=True)
    finally:
        if process.poll() is None:
            bay.send("zone", "quit now")
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=30)


if __name__ == "__main__":
    run()
