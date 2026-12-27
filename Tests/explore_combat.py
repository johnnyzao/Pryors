"""Exercise damage and reticle alignment across a forced death and respawn in TestZone."""
from pathlib import Path
import re
import socket
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SHOTS = [("0", "1"), ("0", "2"), ("1", "1"), ("1", "2")]


def verify(text, code, record):
    if code:
        problem = re.search(r"^(?:Missed|Camera off the server camera): .+", text, re.M)
        if problem:
            raise AssertionError(problem[0])
        if "timeout" in text.lower():
            raise TimeoutError("Respawn scenario timed out")
        raise RuntimeError(f"RespawnNet exited with {code}, see respawn.log")
    hits = re.findall(r"^role=server life=(\d) shot=(\d) loss=(-?\d+) ", text, re.M)
    views = re.findall(r"^role=client life=(\d) shot=(\d) third=([\d.]+) aim=([\d.]+) .*? gap=([\d.]+) ", text, re.M)
    if ([(life, shot) for life, shot, _ in hits] != SHOTS
            or [(life, shot) for life, shot, *_ in views] != SHOTS
            or not re.search(r"^role=server DONE\s*$", text, re.M)
            or not re.search(r"^PASS 4/4 shots land ", text, re.M)):
        raise TimeoutError("Missing or ambiguous server hits or attacker camera samples")
    for marker in ("server life=0 knocked=1", "server life=0 shot down out=1",
                   "server life=1 back ", "client life=1 back "):
        if "role=" + marker not in text:
            raise AssertionError(f"Unconfirmed combat transition: {marker}")
    record("check", name="respawn", lives=2, knocked=True, eliminated=True)
    for (life, shot, loss), (_, _, third, aim, gap) in zip(hits, views):
        record("observed", life=int(life), shot=int(shot), loss=int(loss),
               third=float(third), aim=float(aim), gap_cm=float(gap))
        if int(loss) <= 0 or float(gap) > 10 or float(third) != 1:
            raise AssertionError(f"Miss or camera mismatch in life {life}, shot {shot}")
        if float(aim) < .99:
            raise AssertionError(f"Attacker did not settle into aim in life {life}, shot {shot}")
    record("check", name="shot_damage", losses=[int(row[2]) for row in hits])
    record("check", name="shot_camera", max_gap_cm=max(float(row[4]) for row in views))


def run(seed, folder, record):
    # Dedicated server, attacking client and stationary target. The server resets HP per shot.
    lag = (0, 40, 75)[(seed // 2) % 3]
    with socket.socket(type=socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               "Tests/RespawnNet.ps1", "-Aimed", "-Port", str(port), "-LagMs", str(lag)]
    if seed % 2:
        command.append("-Head")
    path = folder / "respawn.log"
    record("fixture", map="TestZone", distance_m=12, command=command, log=path.name,
           first_target="chest", second_target="head" if seed % 2 else "upper chest", added_rtt_ms=2 * lag)
    with path.open("xb") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    verify(path.read_text(encoding="utf-8-sig", errors="replace"), result.returncode, record)
