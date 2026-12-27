"""Run with python Tools/RunTest.py -n 3 -- python -B Tests/lot_four_squad.py --development."""
import math
import re
import socket
import tempfile
import time
from pathlib import Path

import open_bay as bay
from field_sound import check, read, stop_all


def start(name, port):
    host = name == "Medic"
    url = ("/Game/Pryors/Maps/TestZone?Admin?Parque?listen?MaxPlayers=3" if host
           else f"127.0.0.1:{port}")
    url += f"?Alpha?Kit?Profile=0?PryorsName={name}"
    args = ["-game", "-AudioMixer", "-NoLiveCoding", "-NoAnalytics", "-NoSteam",
            "-NoCrashDialog", "-NoSplash", "-NoLogTimes", "-forcelogflush", "-multiprocess",
            "-windowed", "-RenderOffscreen", "-ResX=960", "-ResY=600", "-unattended", "-nop4",
            "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-LotFourAudioTest", "-LotFourSquad", f"-UserDir={bay.folder / name}",
            f"-abslog={bay.folder / (name + '.log')}",
            "-ExecCmds=t.MaxFPS 35" + (",Pryors.TestLotFourSquad" if host else "")]
    if host:
        args += [f"-port={port}", "-MULTIHOME=127.0.0.1"]
    bay.sessions[name] = bay.launch_game([*bay.launch, url, *args], cwd=bay.ROOT,
                                         creationflags=bay.subprocess.CREATE_NO_WINDOW)


def wait(marker):
    until = time.monotonic() + 150
    while time.monotonic() < until:
        for name, process in bay.sessions.items():
            check(process.poll() is None, name, "exited", read(name)[-1200:])
        data = read("Medic")
        check("LOT4_SQUAD FAIL" not in data, data[-1600:])
        if marker in data:
            return data
        time.sleep(.25)
    raise TimeoutError((marker, read("Medic")[-1600:]))


XYZ = r"X=([-+0-9.]+) Y=([-+0-9.]+) Z=([-+0-9.]+)"


def validate(host):
    expected = [tuple(map(float, xyz)) for xyz in re.findall(r"LOT4_SQUAD (?:point|chest)=" + XYZ, host)]
    check(len(expected) == 4, expected)
    for who in ("Medic", "Scout", "Rival"):
        data = read(who)
        check("Fatal error:" not in data and "Ensure condition failed" not in data, who)
        lines = re.findall(r"LOT4_AUDIO play event=([1-4]) net=(\d+) (.*)", data)
        allied = who != "Rival"
        ids = [int(event) for event, _, _ in lines]
        check(ids == ([1, 2] if allied else []) + [3, 3, 4], who, ids)
        sources = []
        for event, net, details in lines:
            check(int(net) == (2 if who == "Medic" else 3), who, net)
            check("spatial=1 mono=1 attached=0 loop=0" in details, who, details)
            at = tuple(map(float, re.search(" at=" + XYZ, details).groups()))
            sources.append(at)
            if int(event) >= 3:
                near, far = map(float, re.search(r"near=([0-9.]+) far=([0-9.]+)", details).groups())
                check(near > 0 and far == 0, who, details)
        if who == "Medic":
            # The last contact is sampled by DownTick at the actual completion frame.
            check(math.dist(sources[-1], expected[-1]) < 150., "finish away from patient", sources)
            expected.append(sources[-1])
        for event, actual, source in zip(ids, sources, expected if allied else expected[2:]):
            tolerance = 1.0 if event <= 2 else .12
            check(math.dist(actual, source) <= tolerance, who, event, actual, source)
        print(f"PASS {who} spatial events {ids}", flush=True)


def main():
    check(bay.args.development and not bay.args.executable, "Development required")
    bay.folder = Path(tempfile.mkdtemp(prefix="lot-four-squad-", dir=bay.OUTPUT))
    print(bay.folder, flush=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    try:
        start("Medic", port)
        wait("LOT4_SQUAD listening")
        start("Scout", port)
        start("Rival", port)
        validate(wait("LOT4_SQUAD PASS"))
    finally:
        stop_all()


if __name__ == "__main__":
    main()
