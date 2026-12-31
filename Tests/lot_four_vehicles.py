"""Development TestZone, host and guest with active audio. Use Tools/RunTest.py -n 2."""
import argparse
import hashlib
import math
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from field_inventory import ROOT, engine_editor
from pryors_editor import launch_game


EVENTS = (5, 12, 13, 14, 15, 6, 10, 11, 7, 8, 9, 16)
LOOPS = (5, 6, 9, 16)
XYZ = r"X=([-+.\d]+) Y=([-+.\d]+) Z=([-+.\d]+)"


def validate(peer, net, log, origin):
    pattern = (rf"LOT4_AUDIO play event=(\d+) net={net} spatial=1 mono=1 attached=(\d) loop=(\d) "
               rf"gain=([.\d]+) at={XYZ} owner=(\S+) near=([.\d]+) far=([.\d]+)")
    matches = re.findall(pattern, log)
    played = [row for row in matches if int(row[0]) >= 5]
    ids = tuple(int(row[0]) for row in played)
    assert ids == EVENTS, (peer, ids, [line for line in log.splitlines() if "LOT4_" in line])
    assert tuple(map(int, re.findall(r"LOT4_AUDIO stop event=(\d+)", log))) == LOOPS, peer
    result = {}
    for event, attached, loop, gain, x, y, z, owner, near, far in played:
        event = int(event)
        assert attached == loop == str(int(event in LOOPS)), (peer, event)
        assert float(gain) > 0 and float(near) > float(far) == 0, (peer, event)
        assert "PryorsCar" in owner, (peer, owner)
        point = tuple(map(float, (x, y, z)))
        dx, dy, dz = (a-b for a, b in zip(point, origin))
        assert 18 < math.dist(point, origin) < 380, (peer, event, point)
        if event in (5, 6, 9):
            assert dx > 60 and abs(dy) < 10, (peer, event, point)
        if event in (12, 13, 14, 15):
            assert dx < -180 and abs(dy) < 5, (peer, event, point)
        if event == 10:
            assert dy < -20 and dz < -55, (peer, event, point)
        if event == 11:
            assert abs(dy) > 20 and dz > 130, (peer, event, point)
        if event == 7:
            assert dy < -50 and abs(dx) < 5, (peer, event, point)
        if event == 8:
            assert abs(dx) > 60 and abs(dy) > 45 and dz < 0, (peer, event, point)
        result[event] = point
    assert math.dist(result[12], result[13]) < 1 and math.dist(result[14], result[15]) < 1
    assert not re.search(r"Fatal error:|Ensure condition failed|LOT4_VEHICLE FAIL", log)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19953)
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", args.port))
    out = Path(tempfile.mkdtemp(prefix="lot-four-vehicles-", dir=ROOT / "output"))
    print(out, flush=True)
    peers = {}

    def start(peer, url, *extra):
        opts = ["-game", "-LotFourVehicles", "-LotFourAudioTest", "-AudioMixer", "-RenderOffscreen",
                "-windowed", "-ResX=960", "-ResY=600", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
                "-unattended", "-nosplash", "-nop4", "-NoLiveCoding", "-NoAnalytics", "-NoSteam",
                "-NoSaveConfig", "-multiprocess", "-NoCrashDialog", "-NoAssetRegistryCacheWrite",
                "-forcelogflush", "-MULTIHOME=127.0.0.1", "-ExecCmds=t.MaxFPS 35",
                f"-ModelContextProtocolPort={args.port + 10 + len(peers)}", f"-UserDir={out / peer}",
                f"-abslog={out / (peer + '.log')}", *extra]
        proc = launch_game([str(engine_editor()), str(ROOT / "Pryors.uproject"),
                            url + "?Alpha?TestKit=1?TestSide=West", *opts],
                           cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
        peers[peer] = proc
        digest = hashlib.sha256(proc.pryors_module.read_bytes()).hexdigest()
        print(peer, digest, flush=True)
        return digest

    def wait(peer, marker, seconds=180):
        end = time.monotonic() + seconds
        log = ""
        path = out / f"{peer}.log"
        while time.monotonic() < end:
            if path.exists():
                log = path.read_text(encoding="utf-8-sig", errors="replace")
            if "LOT4_VEHICLE FAIL" in log or any(p.poll() is not None for p in peers.values()):
                raise RuntimeError([line for line in log.splitlines() if "LOT4_" in line][-20:] or log[-1800:])
            if marker in log:
                return log
            time.sleep(.25)
        raise TimeoutError((peer, marker, [line for line in log.splitlines() if "LOT4_" in line][-20:]))

    try:
        host = start("host", "/Game/Pryors/Maps/TestZone?listen?Admin?Profile=1", f"-port={args.port}")
        wait("host", f"listening on port {args.port}", 300)
        guest = start("guest", f"127.0.0.1:{args.port}?Profile=1")
        assert host == guest
        server = wait("host", "LOT4_VEHICLE PASS")
        client = wait("guest", "LOT4_AUDIO stop event=16", 20)
        origin = tuple(map(float, re.search("LOT4_VEHICLE ready at=" + XYZ, server).groups()))
        a = validate("host", 2, server, origin)
        b = validate("guest", 3, client, origin)
        for event in EVENTS:
            assert math.dist(a[event], b[event]) < 3, (event, a[event], b[event])
        assert "LOT4_VEHICLE input model=17 pressed=1" in client
        assert "LOT4_VEHICLE input model=8 pressed=1" in client
        print("PASS 12 vehicle sounds on both peers, physical origins, four loop stops, guest input")
    finally:
        for proc in peers.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in peers.values():
            proc.wait(timeout=30)


if __name__ == "__main__":
    main()
