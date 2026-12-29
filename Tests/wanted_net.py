"""Three real Porto peers. Run with python Tools/RunTest.py -n 3 -- Tests/wanted_net.py --development."""
import tempfile
import time
from pathlib import Path
import open_bay as bay


def check(points):
    for who in ("police", "civil", "thief"):
        public = int(points == 10)
        expected = f"points={points} public={public} markers={public if who != 'thief' else 0}"
        deadline = time.monotonic() + 40
        latest = ""
        while time.monotonic() < deadline:
            rows = [line for line in bay.tail(who) if "PRYORS_PURSUIT points=" in line]
            latest = rows[-1] if rows else ""
            if expected in latest:
                break
            time.sleep(.2)
        else:
            raise AssertionError((who, expected, latest))
    print("All peers", points, flush=True)


def exercise():
    flags = (*bay.CITY_FLAGS, "-PryorsWantedTest")
    bay.start("police", "/Game/Pryors/Maps/PortoGaia?listen?Profile=1", "-PryorsPolice",
              f"-port={bay.args.port}", "-MULTIHOME=127.0.0.1", *flags)
    bay.wait("police", "job=1 ", 240)
    bay.start("civil", bay.endpoint + "?Profile=2", *flags)
    bay.wait("civil", "job=2 ", 240)
    bay.start("thief", bay.endpoint + "?Profile=0", *flags)
    bay.wait("thief", "job=0 players=3 ", 240)
    check(0)
    bay.frame("Normal")
    bay.send("police", "pursuit damage")
    bay.wait("police", "PRYORS_PURSUIT protected=100 hit=1 knock=1 revived=1")
    check(0)
    bay.send("police", "pursuit kill")
    check(1)
    bay.frame("Wanted")
    bay.send("police", "pursuit npc")
    check(5)
    bay.send("police", "place safe")
    bay.send("police", "pursuit npc")
    check(9)
    bay.send("police", "place wanted")
    check(10)
    bay.frame("MostWanted")
    bay.send("police", "pursuit npc")
    check(10)
    bay.send("police", "pursuit arrest")
    check(0)
    bay.send("police", "place wanted")
    check(1)
    bay.send("police", "pursuit death")
    check(0)
    print("PASS civilian protection, revival, death, threshold, map audience, arrest and reset")


if __name__ == "__main__":
    bay.folder = Path(tempfile.mkdtemp(prefix="wanted-", dir=bay.OUTPUT))
    print(bay.folder, flush=True)
    if bay.args.capture:
        bay.args.capture.mkdir(parents=True, exist_ok=True)
    try:
        exercise()
    finally:
        for process in bay.sessions.values():
            if process.poll() is None:
                process.terminate()
                process.wait(30)
