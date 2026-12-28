"""Check the house in a rendered standalone TestZone.

python Tools/RunTest.py -n 1 -- Tests/purple_house.py --development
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

sys.path.insert(0, str(bay.ROOT / "Assets/Environments/PurpleHouse"))
import HouseX

h.bay = bay
who = "villa"
sequence = count()
errors = []


def shot(name):
    capture_shot(bay.folder, who, bay.send, name)


def state():
    number = next(sequence)
    bay.send(who, f"purple state {number}", .12)
    text = bay.wait(who, f"PRYORS_PURPLE seq={number} .* end=1", 25)
    row = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)\b", text)}
    row["cue"] = text.split(" cue=")[1].split(" end=")[0]
    return row


def check(ok, label, reading):
    if not ok:
        errors.append((label, reading))
        print("FAIL", label, reading, flush=True)


def pose(x, y, z, yaw, pitch):
    bay.send(who, f"purple pose {x} {y} {z} {yaw} {pitch}", 1.15)


def target(x, y, label):
    for delta, slope in ((40, -7), (0, -7), (60, -12), (25, -13), (-22, -9), (50, -3)):
        pose(x+delta, y, 104, 90, slope)
        row = state()
        if row["cue"] == label:
            break
    check(row["cue"] == label, label, row)
    return row


def walk(x, y, z):
    bay.send(who, f"purple walk {x} {y}", 1.)
    for _ in range(10):
        row = state()
        if abs(row["x"]-x) < 52 and abs(row["y"]-y) < 52 and abs(row["z"]-z) < 24:
            return
        time.sleep(.65)
    check(False, f"walk to {x} {y} {z}", row)


def run():
    packages = bay.ROOT / "Content" / HouseX.PACKAGE.removeprefix("/Game/")
    missing = [part for part in (*HouseX.MESHES, "SM_PurpleKey")
               if not (packages / f"{part}.uasset").is_file()]
    if missing:
        raise RuntimeError(f"Run import_house.py with a renderer before this test. Missing {missing}")
    h.start_checked(who, "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0", "-HeistTest",
                    "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
                    "-ExecCmds=Pryors.TestHouseCamera,t.MaxFPS 35", render=True)
    bay.wait(who, "PRYORS_TESTZONE town furniture=", 240)
    bay.wait(who, r"PRYORS_TESTZONE_STATE .* ms=\d{4,} ", 180)
    pose(270, -850, 101, 115, 8)
    time.sleep(2.)
    shot("arrival")
    pose(1390, -898, 101, 157, 8)
    shot("street")
    row = target(0, -589, "Purple key required")
    check(row["count"] == row["full"] == 13, "thirteen stocked fixtures", row)
    check(row["locked"] and row["blocked"] and not row["key"], "door locked", row)
    shot("locked")
    bay.send(who, "tap use")
    row = state()
    check(row["blocked"] and not row["key"], "denied without a key", row)
    target(124, -590, "Take purple key")
    shot("key")
    bay.send(who, "tap use", 1.)
    row = state()
    check(row["key"] and row["blocked"], "picked up key", row)
    target(0, -589, "Open door")
    bay.send(who, "tap use", 1.5)
    row = state()
    check(row["key"] and not row["blocked"], "key opens leaf", row)
    shot("unlocked")
    pose(-5, -590, 104, 90, -4)
    walk(-5, -252, 100)
    shot("entrance")
    pose(135, -215, 104, 163, -9)
    shot("kitchen")
    pose(520, -200, 104, 90, -5)
    walk(520, 330, 100)
    shot("stairs")
    walk(1295, 330, 424)
    shot("landing")
    walk(1295, 140, 424)
    pose(1110, 130, 428, 180, -6)
    shot("hall")
    pose(1205, -165, 428, 0, -19)
    shot("office")
    pose(600, -190, 104, 18, -6)
    shot("family")
    pose(195, -80, 104, 90, -12)
    shot("shelf")
    bay.send(who, "tap use", 1.)
    shot("shelf-after")
    pose(270, 310, 104, 0, -16)
    shot("drawers")
    bay.send(who, "use on", 2.4)
    bay.send(who, "use off", 4.)
    row = state()
    check(row["opened"] >= 1, "search furniture", row)
    shot("loot")
    bay.send(who, "tap use")
    if errors:
        raise AssertionError(errors)
    print("PASS TestZone", HouseX.NAME, bay.folder, flush=True)


if __name__ == "__main__":
    root = bay.OUTPUT / "PurpleHouse"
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
