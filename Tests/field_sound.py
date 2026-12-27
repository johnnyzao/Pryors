"""Validate FieldSound with an active audio mixer in solo and listen/client.

Run with ``python Tools/RunTest.py -n 2 -- python -B Tests/field_sound.py --development``.
"""
import re
import socket
import tempfile
import time
from pathlib import Path
import open_bay as bay

CUES = tuple(range(10))


def check(ok, *info):
    if not ok:
        raise AssertionError(info)


def start(who, url, port=None):
    opts = ["-game", "-AudioMixer", "-NoLiveCoding", "-NoAnalytics", "-NoSteam",
            "-NoCrashDialog", "-NoSplash", "-NoLogTimes", "-forcelogflush", "-multiprocess",
            "-windowed", "-RenderOffscreen", "-ResX=960", "-ResY=600",
            "-ExecCmds=t.MaxFPS 35" + ("" if who == "client" else ",Pryors.TestFieldSound"),
            "-FieldSoundTest", "-unattended", "-nop4", f"-UserDir={bay.folder / who}",
            f"-abslog={bay.folder / (who + '.log')}"]
    if port:
        opts += [f"-port={port}", "-MULTIHOME=127.0.0.1"]
    check("-nullrhi" not in opts, opts)
    bay.sessions[who] = bay.launch_game([*bay.launch, url, *opts], cwd=bay.ROOT,
                                         creationflags=bay.subprocess.CREATE_NO_WINDOW)


def read(who):
    p = bay.folder / f"{who}.log"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def wait(who, marker, seconds=100):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        proc = bay.sessions[who]
        data = read(who)
        check("FIELD_SOUND FAIL" not in data, who, data[-1200:])
        if marker in data:
            return data
        check(proc.poll() is None, who, "exited early", data[-2500:])
        time.sleep(.15)
    raise TimeoutError((who, marker, read(who)[-2500:]))


def validate(who, data, net):
    matches = re.findall(rf"FIELD_SOUND play id=(\d+) net={net} at=X=([-+0-9.]+) Y=([-+0-9.]+) Z=([-+0-9.]+)", data)
    ids = [int(m[0]) for m in matches]
    check(ids == list(CUES), who, "cue sequence", ids)
    positions = [tuple(map(float, m[1:])) for m in matches]
    check(all(0 <= abs(x) < 1e7 and 0 <= abs(y) < 1e7 and 0 <= abs(z) < 1e7 for x,y,z in positions), who, positions)
    check("Fatal error:" not in data and "Ensure condition failed" not in data, who)
    gains = re.findall(r"spatial=1 channels=1 gain=([0-9.]+),([0-9.]+),([0-9.]+)", data)
    check(len(gains)==10 and all(float(a)>float(b)>float(c)==0 for a,b,c in gains), who, gains)
    origin = read("host") if who=="client" else data
    sources = re.findall(r"FIELD_SOUND source id=\d+ at=X=([-+0-9.]+) Y=([-+0-9.]+) Z=([-+0-9.]+)", origin)
    check(len(sources)==10 and len(set(sources))>=2, who, sources)
    for expected, actual in zip(sources,positions):
        check(all(abs(float(a)-b) <= .11 for a,b in zip(expected,actual)),who,expected,actual)
    print(f"PASS {who}: 10 cues, source positions logged", flush=True)


def stop_all():
    for proc in bay.sessions.values():
        if proc.poll() is None:
            proc.terminate()
    for proc in bay.sessions.values():
        if proc.poll() is None:
            proc.wait(30)
    bay.sessions.clear()


def main():
    check(bay.args.development and not bay.args.executable, "Development required")
    out = bay.OUTPUT / "field-sound"
    out.mkdir(exist_ok=True, parents=True)
    bay.folder = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    try:
        print("Logs",bay.folder,flush=True)
        start("solo", "/Game/Pryors/Maps/PortoGaia?Profile=0")
        validate("solo", wait("solo", "FIELD_SOUND PASS", 100), 0)
        stop_all()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.bind(("127.0.0.1", bay.args.port))
        start("host", "/Game/Pryors/Maps/PortoGaia?listen?Profile=0", bay.args.port)
        wait("host", "FIELD_SOUND ready net=2")
        start("client", f"127.0.0.1:{bay.args.port}?Profile=0")
        host = wait("host", "FIELD_SOUND PASS net=2", 100)
        client = wait("client", "FIELD_SOUND play id=9 net=3", 100)
        validate("host", host, 2)
        validate("client", client, 3)
    finally:
        stop_all()
    print("PASS FieldSound solo and multiplayer", flush=True)


if __name__ == "__main__":
    main()
