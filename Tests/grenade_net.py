"""Compare the remote client's held grenade line with authoritative 90 Hz samples."""
import math
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from field_inventory import ROOT, Probe, engine_editor
from pryors_editor import launch_game
from pryors_output import OUTPUT


def start(folder, url, port, *flags):
    folder.mkdir()
    process = launch_game([
        str(engine_editor()), str(ROOT / "Pryors.uproject"), url, "-game", "-RenderOffscreen",
        "-NoSound", "-nosplash", "-nop4", "-NoLiveCoding", "-unattended", "-NoSteam",
        "-multiprocess", "-NoAssetRegistryCacheWrite", "-NoSaveConfig", "-NoAnalytics",
        "-NoCrashDialog", "-forcelogflush", "-windowed", "-ResX=960", "-ResY=600",
        "-ExecCmds=t.MaxFPS 45", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
        f"-ModelContextProtocolPort={port}", f"-UserDir={folder / 'user'}",
        f"-abslog={folder / 'field.log'}", f"-PryorsBayProbe={folder / 'field.cmd'}",
        "-PryorsFieldTest", "-CalderaTest", "-GrenadePathTest", *flags,
    ], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    return Probe(process, folder)


def read(probe, offset):
    if not probe.log_file.exists():
        return ""
    with probe.log_file.open("rb") as stream:
        stream.seek(offset)
        return stream.read().decode(errors="replace")


def wait(probe, pattern, offset=0, timeout=12):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        text = read(probe, offset)
        if re.search(pattern, text):
            return text
        if probe.process.poll() is not None:
            break
        time.sleep(.1)
    print([line[:150] for line in text.splitlines() if any(k in line for k in ("Flight","Grenade","FIELD_PROBE","KIT slot"))][-12:],flush=True)
    raise RuntimeError((probe.log_file, pattern, text[-500:]))


def key(client, name, down):
    client.send(f"field 1 flightKey {name} {'on' if down else 'off'}")
    time.sleep(.25)


def vector(point):
    return tuple(map(float, point.split(",")))


def throw(host, client, left):
    a, b = [p.log_file.stat().st_size for p in (host, client)]
    for _ in range(5):
        offset=host.log_file.stat().st_size
        host.sequence += 1
        host.send(f"field {host.sequence} flightEquip")
        gear = wait(host, r"FlightEquip slot=\d+ left=\d", offset)
        if "FlightEquip slot=1" in gear:
            break
        time.sleep(1)
    assert f"FlightEquip slot=1 left={left}" in gear, gear.split("FlightEquip")[-1][:80]
    time.sleep(.95)
    key(client, "throw", True)
    wait(client, f"FlightLine left={left} held=1", b)
    time.sleep(.5)
    key(client, "throw", False)
    data = wait(host, "FlightSample hit=1 floor=1", a)
    assert f"FlightStart left={left} remote=1" in data
    before_release = wait(client, "GrenadeInput release", b).split("GrenadeInput release", 1)[0]
    held = re.findall(rf"FlightLine left={left} held=1 first=(\d+) path=([^\r\n]+)", before_release)
    first, points = held[-1]
    expected = list(map(vector, points.split()))[1:]
    samples = re.findall(r"FlightSample hit=(\d) floor=(\d) path=([0-9.,-]+)", data)
    actual = [vector(row[2]) for row in samples[:next(i for i,row in enumerate(samples,1) if row[1]=="1")]]
    hit = next(i for i,row in enumerate(samples,1) if row[0]=="1")
    errors = [math.dist(x,y) for x,y in zip(expected, actual)]
    landing = math.dist(expected[-1], actual[-1])
    print(f"left={left} steps={len(expected)}/{len(actual)} first={first}/{hit} "
          f"max_cm={max(errors):.2f} mark={expected[-1]} server={actual[-1]} landing_cm={landing:.2f}", flush=True)
    time.sleep(2.5)
    return abs(int(first)-hit)<=1 and abs(len(expected)-len(actual))<=1 and max(errors)<=6 and landing<=6


def main():
    OUTPUT.mkdir(exist_ok=True)
    with socket.socket(type=socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    with tempfile.TemporaryDirectory(dir=OUTPUT,prefix="grenade-net-") as name:
        folder=Path(name)
        print(folder,flush=True)
        probes=[]
        try:
            host=start(folder/"host","/Game/Pryors/Maps/TestZone?listen?Parque?Profile=0",19401,
                       f"-port={port}","-MULTIHOME=127.0.0.1")
            probes.append(host)
            wait(host,"humans=1 ",timeout=180)
            client=start(folder/"client",f"127.0.0.1:{port}?Profile=1",19402)
            probes.append(client)
            for p in probes:
                wait(p,"humans=2 ",timeout=180)
                print(p.process.pryors_module,flush=True)
            assert host.process.pryors_module == client.process.pryors_module
            time.sleep(2)
            results=[]
            for i in range(4):
                if i:
                    key(client,"N",True)
                    key(client,"N",False)
                    time.sleep(.5)
                results.append(throw(host,client,i%2))
            assert all(results), results
        finally:
            import sys
            if sys.exc_info()[0]:
                for p in probes:
                    if p.log_file.exists():
                        (folder.parent/(folder.name+p.log_file.parent.name+".log")).write_bytes(p.log_file.read_bytes())
            for p in reversed(probes):
                if p.process.poll() is None:
                    p.process.terminate()
                p.process.wait(timeout=30)


if __name__=="__main__":
    main()
