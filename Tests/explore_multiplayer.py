"""Cross-check real case transfers, contested ownership and recovery after disconnect."""
from pathlib import Path
import re
import socket
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def verify(text, code, record):
    if "PRYORS_TEST FAIL" in text:
        raise AssertionError("Balcony failed, see balcony.log")
    if code:
        if "Timed out" in text:
            raise TimeoutError("Balcony timed out")
        raise RuntimeError(f"Walkthrough exited with {code}, see balcony.log")

    final = {}
    steps = {}
    for peer, count in (("host", 15), ("client", 8)):
        verdict = re.findall(rf"^{peer} PRYORS_TEST PASS Balcony step={count} rev=(\d+) .*?"
                            r" owner=(-?\d+) flying=(\d) car=(-?\d+) ", text, re.M)
        samples = re.findall(rf"^{peer} .*?PRYORS_CHECK step=(\d+) dt=\S+ rev=(\d+) "
                             r"owner=(-?\d+) flying=(\d) car=(-?\d+) ", text, re.M)
        if len(verdict) != 1 or [int(row[0]) for row in samples] != list(range(count)):
            raise TimeoutError(f"Missing or ambiguous {peer} Balcony steps")
        final[peer] = tuple(map(int, verdict[0]))
        steps[peer] = [tuple(map(int, row[1:])) for row in samples]
        record("observed", peer=peer, steps=steps[peer], final=final[peer])

    # The host resets each throw fixture before logging the catch. Compare airborne
    # revisions and the settled pickup instead of comparing non-simultaneous frames.
    client, host = steps["client"], steps["host"]
    base = client[0][0]
    if ([row[0] - base for row in client] != [0, 1, 3, 4, 6, 7, 8, 10]
            or [client[i][2:] for i in range(6)] != [(1, -1), (0, 0), (1, -1), (0, 1), (1, -1), (0, -1)]
            or client[6][1:] != (host[0][1], 0, -1)
            or any(host[h] != client[c] for h, c in ((2, 0), (5, 2), (8, 4), (9, 5), (11, 6), (12, 7)))):
        raise AssertionError("Divergent flight, cargo or ownership revisions")
    record("check", name="case_replication", first_revision=base, catches=2)
    if (client[7] != final["client"] or client[7][1] < 0 or host[13] != (base + 11, -1, 0, -1)
            or final["host"] != (base + 12, host[0][1], 0, -1)
            or final["host"][1] < 0 or final["host"][1] == final["client"][1]):
        raise AssertionError("Case did not return to the host after the client disconnected")
    record("check", name="case_recovery", winner=final["client"][1], recovered_by=final["host"][1],
           revision=final["host"][0])


def run(seed, folder, record):
    lag = (0, 40, 75)[seed % 3]
    fps = (60, 30, 120)[seed // 3 % 3]
    with socket.socket(type=socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               "Tests/Walkthrough.ps1", "-Scenario", "Balcony", "-Pair", "-NoCapture",
               "-Port", str(port), "-LagMs", str(lag), "-Fps", str(fps)]
    path = folder / "balcony.log"
    record("fixture", map="TestZone", trials=3, command=command, log=path.name,
           added_rtt_ms=2 * lag, fps_cap=fps)
    with path.open("xb") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    verify(path.read_text(encoding="utf-8-sig", errors="replace"), result.returncode, record)
