"""Check House Y in a rendered standalone TestZone.

python Tools/RunTest.py -n 1 -- Tests/house_y.py --development
"""
from itertools import count
from pathlib import Path
import re
import sys
import tempfile
import time

import open_bay as bay
import heist_network as h
from furniture_capture import capture_shot

sys.path.insert(0, str(bay.ROOT / "Assets/Environments/HouseY"))
import HouseY

h.bay = bay
who = "estate"
sequence = count()
errors = []


def shot(name):
    capture_shot(bay.folder, who, bay.send, name)


def state():
    number = next(sequence)
    bay.send(who, f"estate state {number}", .12)
    text = bay.wait(who, f"PRYORS_HOUSE_Y seq={number} .* end=1", 25)
    row = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)\b", text)}
    row["cue"] = text.split(" cue=")[1].split(" end=")[0]
    return row


def check(ok, label, reading):
    if not ok:
        errors.append((label, reading))
        print("FAIL", label, reading, flush=True)


def pose(x, y, z, yaw, pitch):
    bay.send(who, f"estate pose {x} {y} {z} {yaw} {pitch}", 1.15)


def target(x, y, label):
    for delta, slope in ((40, -7), (0, -7), (60, -12), (25, -13), (-22, -9), (50, -3)):
        pose(x+delta, y, 104, 90, slope)
        row = state()
        if row["cue"] == label:
            break
    check(row["cue"] == label, label, row)
    return row


def walk(x, y, z):
    bay.send(who, f"estate walk {x} {y}", 1.)
    for _ in range(10):
        row = state()
        if abs(row["x"]-x) < 52 and abs(row["y"]-y) < 52 and abs(row["z"]-z) < 24:
            return
        time.sleep(.65)
    check(False, f"walk to {x} {y} {z}", row)


def run():
    packages = bay.ROOT / "Content" / HouseY.PACKAGE.removeprefix("/Game/")
    missing = [part for part in ("SM_"+p for p in HouseY.MESHES)
               if not (packages / f"{part}.uasset").is_file()]
    if missing:
        raise RuntimeError(f"Run import_house_y.py with a renderer before this test. Missing {missing}")
    h.start_checked(who, "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0", "-HeistTest",
                    "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
                    "-ExecCmds=t.MaxFPS 35", render=True)
    bay.wait(who, "PRYORS_TESTZONE town furniture=", 240)
    bay.wait(who, r"PRYORS_TESTZONE_STATE .* ms=\d{4,} ", 180)
    pose(140, -2460, 101, 94, 7)
    time.sleep(2.)
    shot("court")
    pose(0, -1170, 101, 90, 8)
    shot("porch")
    row = target(0, -719, "Purple key required")
    check(row["count"] == row["full"] == len(HouseY.CACHE), "all fixtures stocked", row)
    check(row["locked"] and row["blocked"] and not row["key"], "door locked", row)
    bay.send(who, "tap use")
    row = state()
    check(row["blocked"] and not row["key"], "denied without a key", row)
    target(124, -720, "Take purple key")
    shot("key")
    bay.send(who, "tap use", 1.)
    row = state()
    check(row["key"] and row["blocked"], "picked up key", row)
    target(0, -719, "Open door")
    bay.send(who, "tap use", 1.5)
    row = state()
    check(row["key"] and not row["blocked"], "key opens leaf", row)
    pose(-5, -720, 104, 90, -4)
    walk(-5, -330, 100)
    pose(0, -423, 104, 90, 6)
    shot("foyer")
    walk(0, 854, 500)
    shot("landing")
    pose(-313, 847, 504, -71, -15)
    shot("gallery")
    pose(-1174, -265, 504, -146, -11)
    shot("suite")
    pose(1190, -300, 504, -58, -13)
    shot("study")
    pose(-1120, -307, 104, -144, -9)
    shot("salon")
    pose(-1148, 177, 104, 138, -7)
    shot("billiards")
    pose(1264, 198, 104, 69, -11)
    shot("kitchen")
    pose(1540, -801, 104, 70, -9)
    shot("workshop")
    pose(1820, -376, 104, 90, 7)
    walk(1820, 850, 500)
    shot("service")
    pose(66, -409, 504, -90, -11)
    walk(66, -730, 500)
    shot("balcony")
    pose(822, -116, 104, 0, -16)
    shot("drawers")
    bay.send(who, "use on", 2.4)
    bay.send(who, "use off", 4.)
    row = state()
    check(row["opened"] >= 1, "search furniture", row)
    shot("loot")
    bay.send(who, "tap use")
    if errors:
        raise AssertionError(errors)
    print("PASS TestZone House Y", bay.folder, flush=True)


if __name__ == "__main__":
    root = bay.OUTPUT / "HouseY"
    root.mkdir(exist_ok=True)
    bay.folder = Path(tempfile.mkdtemp(prefix="Play-", dir=root))
    print(bay.folder, flush=True)
    try:
        run()
    finally:
        for proc in bay.sessions.values():
            if proc.poll() is None:
                proc.terminate()
            proc.wait(30)
