"""Check the legendary shop in isolation or use RunTest.py with --game for the complete visit."""
import argparse
import os
from pathlib import Path
import re
import runpy
import socket
import subprocess
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
FAMILY = ROOT / "Assets/Environments/LegendaryJeweller"
SOURCE = ROOT / "Source/Pryors"
PACKAGES = ROOT / "Content/Pryors/Environments/LegendaryJeweller"
ITEMS = ("Necklace", "Watch", "Ring", "Diamonds")


def check_geometry():
    import sys
    sys.path.insert(0,str(FAMILY))
    gallery = runpy.run_path(str(FAMILY / "hall.py"))
    plan = (SOURCE / "Visuals/LegendaryGalleryPlan.inl").read_text(encoding="utf-8")
    rows = re.findall(r"^GALLERY_FIXTURE\(([-0-9,]+)\)",plan,re.M)
    pieces = [tuple(map(int,row.split(","))) for row in rows]
    assert len(set(pieces)) == len(pieces) == 30
    assert sum(m==12 for m,*_ in pieces)==22
    assert sum(m==8 for m,*_ in pieces)==6
    assert sum(m==7 for m,*_ in pieces)==2
    visuals = (SOURCE / "Visuals/PryorsLegendaryJeweller.inl").read_text(encoding="utf-8")
    rows = visuals.partition("Cabinets[]={")[2].partition("};")[0]
    placed = [tuple(map(int,row.split(","))) for row in re.findall(r"{([-0-9,]+)}",rows)]
    assert placed == list(gallery["CABINETS"]) and len(placed) == 11
    shell = None
    counts = []
    for lod in range(3):
        data, boxes = gallery["make"](lod)
        counts.append(sum(len(points) for points in data.values())//3)
        if shell is None:
            shell = boxes
        assert shell == boxes and len(boxes) == 79
        with (FAMILY / f"SM_LegendaryGallery_LOD{lod}.glb").open("rb") as model:
            assert model.read(4) == b"glTF"
        assert set(gallery["MATS"]) == set(data)
    assert counts[0] > counts[1] > counts[2]
    assert shell[0][3]*shell[0][4] == 900 * 10000
    def blocks(x, y, z):
        return any(abs(x-i)<w/2 and abs(y-j)<d/2 and abs(z-k)<h/2 for i,j,k,w,d,h in shell)
    for x in range(-1799,1800,2):
        for z in (5,94,192,291):
            assert blocks(x,1238,z) == (abs(x)>100), (x,z)
        assert blocks(x,1238,293)
        assert blocks(x,-1238,120)
    assert blocks(-159,1292,97) and not blocks(-159,1292,99)
    barriers = [(x,y,w,d) for x,y,z,w,d,h in shell if z+h/2>5 and z-h/2<195]
    for model,x,y,z,yaw in pieces:
        assert z==4
        w,d = {12:(62,150),8:(95,82),7:(48,38)}[model]
        for a,b,width,depth in barriers:
            assert abs(a-x)*2>=width+w or abs(b-y)*2>=depth+d, ((x,y),(a,b))
        barriers.append((x,y,w,d))
    def walk(x,y):
        for a,b,width,depth in barriers:
            assert abs(x-a)>=width/2+45 or abs(y-b)>=depth/2+45, ((x,y),(a,b))
    # A full-size capsule must get from the street into the hall and to each rear room.
    for y in range(-1070,1900,10): walk(0,y)
    for x in range(-1500,1500,10): walk(x,100)
    for x in (-1200,0,1200):
        for y in range(-1040,-277,10): walk(x,y)
    for x in range(-1620,1621,10): walk(x,1075)
    for s in (-1,1):
        for y in range(-405,1076,10): walk(s*1520,y)
    for model,x,y,z,yaw in pieces:
        dx,dy={0:(115,0),180:(-115,0),90:(0,115)}[yaw]
        walk(x+dx,y+dy)
    # Room to stand before every shelf bay of the wall cabinets, on one side or the other.
    for x,y,yaw in placed:
        dx,dy={0:(1,0),180:(-1,0),90:(0,1)}[yaw]
        for t in (-90,0,90): walk(x+dx*(95 if dx else 0)+dy*t,y+dy*95+dx*t)
    print("PASS 900 m2, one entry, eight sealed windows, accessible aisles, three back rooms, 22 cases, eight safes",counts,flush=True)


def visit():
    if not os.getenv("PRYORS_IN_QUEUE"):
        raise SystemExit("Use python Tools/RunTest.py -n 1 -- Tests/testzone_legendary_jeweller.py --game")
    from pryors_editor import launch_game, powershell
    required = ["SM_LegendaryHall"] + ["Goods/SM_Jeweller"+x for x in (*ITEMS, "WindowBust")]
    missing = [mesh for mesh in required if not (PACKAGES/(mesh+".uasset")).is_file()]
    assert not missing, missing
    # A running combined build can replace both the manifest and the old DLL.
    module = powershell("(& ./Tools/Wait-PryorsModule.ps1).Name").splitlines()[-1].decode("ascii")
    latest = (ROOT/"Binaries/Win64"/module).stat().st_mtime
    assert latest >= (SOURCE/"Tests/PryorsJewellerAccessTest.cpp").stat().st_mtime, "Build pending"
    folder = ROOT / "output/legendary-jeweller" / datetime.now().strftime("visit-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    print(folder, flush=True)
    log = folder / "test.log"
    engine = os.getenv("UE_ROOT")
    if not engine:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EpicGames\Unreal Engine\5.9") as key:
            engine = winreg.QueryValueEx(key, "InstalledDirectory")[0]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    command = [Path(engine)/"Engine/Binaries/Win64/UnrealEditor-Cmd.exe", ROOT/"Pryors.uproject",
               "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1", "-game", "-RenderOffscreen",
               "-windowed", "-ResX=1536", "-ResY=900", "-nosplash", "-unattended", "-multiprocess",
               "-nop4", "-NoLiveCoding", "-NoSteam", "-NoSound", "-NoAnalytics", "-NoCrashDialog",
               "-NoAssetRegistryCacheWrite", "-NoSaveConfig", "-NoVSync", "-forcelogflush", "-ExecCmds=t.MaxFPS 35",
               "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
               f"-ModelContextProtocolPort={port}", "-JewellerAccessTest", f"-JewellerShots={folder}", f"-abslog={log}"]
    with (folder/"console.log").open("wb") as stream:
        game = launch_game(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                           stdout=stream, stderr=subprocess.STDOUT)
        print("Development", game.pryors_module, game.pid, flush=True)
        try:
            code = game.wait(timeout=600)
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(timeout=30)
    messages = log.read_text(encoding="utf-8-sig",errors="replace")
    for line in messages.splitlines():
        if "JEWELLER_ACCESS" in line or "LegendaryJeweller" in line and "Error:" in line:
            print(line)
    assert code == 0 and "JEWELLER_ACCESS FAIL" not in messages, (code,log)
    for record in ("wrong_kind=143","open=1","reachable=190","windows=sealed cases=22 stock=88 safes=8 loose=190","direct=4","ring=1 remaining=3","PASS"):
        assert "JEWELLER_ACCESS "+record in messages, (record,log)
    for name in ("street","interior","tray","reverse","loot","workshop","window"):
        assert (folder/(name+".png")).stat().st_size>10000, name
    print("PASS legendary key and door, glass, stock, backpack transfer, refill and seven captures", folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", action="store_true")
    args = parser.parse_args()
    check_geometry()
    if args.game:
        visit()
