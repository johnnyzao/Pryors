"""Visit Cedar Estate with a clean TestZone profile and real interaction input.

python -B Tools/RunTest.py -n 1 -- Tests/cedar_estate.py --development
"""
from itertools import count
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile
import time

import open_bay as bay
from furniture_capture import capture_shot
import heist_network as heist

heist.bay = bay

actor = "cedar"
seq = count()
issues = []


def view(name):
    capture_shot(bay.folder, actor, bay.send, name)
    assert (bay.folder / f"{name}.png").stat().st_size > 2048


def state():
    number = next(seq)
    bay.send(actor, f"cedar state {number}", .15)
    line = bay.wait(actor, f"PRYORS_CEDAR seq={number} .* end=1", 50)
    row = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)\b", line)}
    row["cue"] = line.split(" cue=")[1].split(" end=")[0]
    return row


def verify(ok, msg, data):
    if not ok:
        issues.append((msg, data))
        print("FAIL", msg, data, flush=True)


def pose(x,y,z,yaw,pitch):
    bay.send(actor, f"cedar pose {x} {y} {z} {yaw} {pitch}", 1.35)


def door(x, text):
    for lateral, tilt in ((40,-7),(0,-7),(50,-10),(26,-12),(-18,-6)):
        pose(x+lateral,-1169,104,90,tilt)
        row = state()
        if row["cue"] == text:
            return row
    verify(False, text, row)
    return row


def walk(x,y,z):
    bay.send(actor,f"cedar walk {x} {y}",.7)
    for _ in range(18):
        row = state()
        if abs(row["x"]-x)<45 and abs(row["y"]-y)<45 and abs(row["z"]-z)<27:
            return row
        time.sleep(.44)
    verify(False,f"walk {x} {y} {z}",row)
    return row


def run():
    pkg = bay.ROOT / "Content/Pryors/Environments/CedarEstate"
    for mesh in ("SM_Exterior","SM_Interior"):
        assert (pkg / f"{mesh}.uasset").exists(), mesh
    heist.start_checked(actor,"/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0",
              "-HeistTest", "-multiprocess", "-CedarEstateReview", "-NoSaveConfig",
              "-NoAssetRegistryCacheWrite",render=True)
    file = bay.sessions[actor].pryors_module
    with file.open("rb") as stream:
        print(file.name,hashlib.file_digest(stream,"sha256").hexdigest(),flush=True)
    # Busy practice worlds can emit more than the probe tail during a single frame.
    log = bay.folder / f"{actor}.log"
    deadline = time.monotonic() + 480
    while time.monotonic() < deadline and bay.sessions[actor].poll() is None:
        data = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if "PRYORS_TESTZONE town furniture=" in data and "CEDAR_ESTATE at the entrance" in data:
            break
        time.sleep(.5)
    else:
        raise RuntimeError(f"Missing furniture or arrival event in {log}")
    verify(data.count("CEDAR_ESTATE furniture=") == 46, "fixture spawn count", data.count("CEDAR_ESTATE furniture="))
    for line in data.splitlines():
        if "CedarEstate/" in line and ("Error:" in line or "Failed to load" in line):
            verify(False, "asset load", line)
    bay.wait(actor,r"PRYORS_TESTZONE_STATE .* ms=\d{4,} ",180)
    time.sleep(2.4)
    row=state()
    verify(abs(row["x"]-100)<28 and abs(row["y"]+1710)<40,"review position",row)
    verify(row["count"]==row["full"]==46 and row["upper"]==24,"stocked on both floors",row)
    verify(row["camera"]==1 and row["safe"]==1 and row["carried"]==0,"camera and safe contents",row)
    view("arrival")
    pose(0,-3060,100,90,8)
    view("front")
    pose(-1810,-2850,100,47,8)
    view("courtyard")
    pose(0,-3850,100,90,3)
    walk(0,-2920,94)
    view("approach")
    row=door(0,"Purple key required")
    verify(row["locked"] and row["blocked"] and not row["key"],"closed",row)
    view("locked")
    bay.send(actor,"tap use",1.)
    row=state()
    verify(row["blocked"] and not row["key"],"refuses entry",row)
    time.sleep(2.)
    door(124,"Take purple key")
    view("key")
    bay.send(actor,"tap use",1.)
    row=state()
    verify(row["key"] and row["blocked"],"key in pack",row)
    door(0,"Open door")
    bay.send(actor,"tap use",1.5)
    row=state()
    verify(row["key"] and not row["blocked"],"opened by key",row)
    view("open")
    pose(-5,-1185,104,90,-4)
    walk(-5,-525,98)
    view("hall")
    pose(185,-720,104,102,7)
    view("gallery")
    pose(-372,-276,104,180,-14)
    view("camera")
    bay.send(actor, "tap use", 1.5)
    row=state()
    if not row["carried"] and row["camera"]:
        pose(-365,-276,104,180,-12)
        bay.send(actor, "tap use", 1.5)
        row=state()
    verify(row["camera"]==0 and row["carried"]==1,"shelf pickup",row)
    view("collected")
    pose(0,-410,104,90,1)
    walk(0,0,98)
    view("stairs")
    walk(0,900,458)
    view("landing")
    walk(375,900,458)
    walk(375,0,458)
    view("balcony")
    walk(1460,0,458)
    walk(1460,284,458)
    pose(1585,244,467,0,-13)
    view("safe")
    # Model 8 takes five game seconds in the TestZone. Poll for actual completion
    # because game time can advance slowly during parallel rendered sessions.
    for depth,side,tilt in ((149,-40,-13), (125,-22,-12), (138,0,-15)):
        pose(1734-depth,284+side,467,0,tilt)
        bay.send(actor,"use on",5.5)
        for _ in range(10):
            row=state()
            if row["safe"]==2:
                break
            time.sleep(.65)
        bay.send(actor,"use off",.5)
        if row["safe"]==2:
            break
    time.sleep(3.2)
    row=state()
    verify(row["safe"]==2,"office safe searched",row)
    verify(row["camera"]==0 and row["carried"]==1,"shelf stays looted from opposite wing",row)
    view("contents")
    if row["safe"]==2:
        bay.send(actor,"tap use",.8)
    pose(350,50,466,-84,-11)
    view("overlook")
    pose(893,-35,461,-92,-6)
    view("suite")
    pose(-923,-189,104,-81,-7)
    view("dining")
    pose(-1335,307,104,125,-6)
    view("cellar")
    if issues:
        raise AssertionError(issues)
    print("PASS Cedar estate",bay.folder,flush=True)


if __name__=="__main__":
    parent=bay.OUTPUT / "CedarEstate"
    parent.mkdir(exist_ok=True)
    bay.folder=Path(tempfile.mkdtemp(prefix="Play-",dir=parent))
    print(bay.folder,flush=True)
    try:
        run()
    finally:
        for proc in bay.sessions.values():
            if proc.poll() is None:
                bay.send(actor,"quit now")
                try:
                    proc.wait(25)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(30)
