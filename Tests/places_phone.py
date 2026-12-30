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


XYZ = r"X=([-+.\d]+) Y=([-+.\d]+) Z=([-+.\d]+)"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19731)
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", args.port))
    out = Path(tempfile.mkdtemp(prefix="places-phone-", dir=ROOT / "output"))
    print(out, flush=True)
    peers = {}

    def start(peer, url, *extra):
        opts = ["-game", "-PlacesPhoneTest", "-AudioMixer", "-RenderOffscreen",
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

    def wait(peer, marker, seconds=480):
        end = time.monotonic() + seconds
        log = ""
        path = out / f"{peer}.log"
        while time.monotonic() < end:
            if path.exists():
                log = path.read_text(encoding="utf-8-sig", errors="replace")
            if "PLACES_TEST FAIL" in log or any(p.poll() is not None for p in peers.values()):
                raise RuntimeError([line for line in log.splitlines() if "PLACES_" in line][-20:] or log[-1800:])
            if marker in log:
                return log
            time.sleep(.25)
        raise TimeoutError((peer, marker, [line for line in log.splitlines() if "PLACES_" in line][-20:]))

    try:
        host = start("host", "/Game/Pryors/Maps/TestZone?listen?Admin?Profile=1", f"-port={args.port}")
        wait("host", f"listening on port {args.port}", 480)
        guest = start("guest", f"127.0.0.1:{args.port}?Profile=1")
        assert host == guest

        points = []
        for peer, net in [('host', 2), ('guest', 3)]:
            log = wait(peer, 'PLACES_TEST PASS')
            assert not re.search('Fatal error:|Ensure condition failed|PLACES_TEST FAIL', log)
            hits = re.findall(rf'PLACES_AUDIO id=(\d+) net={net} playing=1 spatial=(?:0|1) loop=(\d) at={XYZ} near=1.000 far=0.000', log)
            ids = [int(h[0]) for h in hits]
            around = re.findall(rf'PLACES_AUDIO id=(\d+) net={net} playing=1 spatial=0', log)
            assert set(around) == {'4','8'}, around # the open air is stereo, the rest is a point
            assert set(ids) == set(range(1,11)), (peer, ids)
            for i in (1,2,3,5,8,10):
                assert ids.count(i)==1, (i,ids)
            assert ids.count(6)==2
            assert all(int(h[1])==(int(h[0]) in (4,5,6,8,10)) for h in hits)
            pos = {int(h[0]): tuple(map(float,h[2:])) for h in hits}
            assert pos[1]==pos[2]==pos[3] and pos[9]==pos[10]
            assert {tuple(map(float,h[2:])) for h in hits if h[0]=='6'}=={(-733,548,-885),(733,548,-885)}
            assert pos[7][2] < -800
            points.append(pos)
            print(peer, ids, pos, flush=True)
        for i in (1,2,3,5,6,7,8,9,10):
            assert math.dist(points[0][i],points[1][i])<1, i
        print('PASS ten local audio paths on listen host and remote client, two fans and paired kettle origins')
    finally:
        for proc in peers.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in peers.values():
            proc.wait(timeout=30)


if __name__ == "__main__":
    main()
