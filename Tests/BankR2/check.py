"""Check both exits, both directions, on each network peer. Keep telemetry gaps visible."""
from collections import defaultdict
import json
from pathlib import Path
import re
from statistics import median
import sys


def check_peer(path, expected, server):
    log = path.read_text(encoding="utf-8-sig", errors="replace")
    modes = set(re.findall(r"DUAL SIM \d+ (\d+ \d+ \d+)", log))
    if modes != {expected} or "DUAL DONE" not in log:
        raise ValueError(f"{path.name} incomplete or unexpected network settings {modes}")
    if server and log.count("Join succeeded:") < 2:
        raise ValueError("Both players must join the dedicated server")
    tracks = defaultdict(list)
    for line in log.splitlines():
        if "DUAL POS " in line:
            index, t, role, x, y, z = map(float, line.split("DUAL POS ")[1].split())
            if t > 1.3:
                tracks[int(index), t].append((x, y, z, role))
    report = {}
    ping = [float(p) for t, p in re.findall(r"DUAL PING (\d+) ([\d.]+)", log)
            if int(t) >= 5 and float(p) > 0]
    if ping:
        report["median_ping_ms"] = median(ping)
    packets = [list(map(int, row.split())) for row in
               re.findall(r"DUAL PACKETS (\d+ \d+ \d+ \d+ \d+)", log)]
    if packets:
        report["lost_in_out"] = [packets[-1][i] - packets[0][i] for i in (2, 4)]
    for i in range(4):
        rows = [(t, *sorted(v, key=lambda p: abs(p[1]))) for (n, t), v in tracks.items()
                if n == i and len(v) == 2]
        if not rows:
            raise ValueError(f"Missing paired samples for {path.name} round {i}")
        sign = 1 if i % 2 == 0 else -1
        direction = 1 if i < 2 else -1
        roles = [3, 3] if server else [1, 2]
        valid = all(abs(a[1]-sign*1305) < 10 and abs(b[1]-sign*1425) < 10
                    and abs(a[2]-6194) < 10 and abs(b[2]-6194) < 10
                    and sorted([a[3], b[3]]) == roles for _, a, b in rows)
        dx = [(a[0]-b[0])*direction for _, a, b in rows]
        reversals = [j for j in range(1, len(dx)) if dx[j-1] > 0 >= dx[j]]
        goals = (3570, 4200) if direction == 1 else (4200, 3570)
        arrived = all(abs(p[0]-goal) < 20 for p, goal in zip(rows[-1][1:], goals))
        near = min(rows, key=lambda r: abs(r[1][0]-r[2][0]))
        sampled = abs(near[1][0]-near[2][0]) < 35 and all(3780 < p[0] < 3990 for p in near[1:])
        report[str(i)] = dict(exit="B" if sign == 1 else "A", samples=len(rows),
                              passed=valid and dx[0] > 590 and dx[-1] < -580 and arrived and len(reversals) == 1,
                              close_sample=sampled, start=rows[0], end=rows[-1],
                              transitions=[rows[j-1:j+1] for j in reversals])
    return report


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    settings = " ".join(sys.argv[2:5])
    result = {"map_sha256": (folder/"map.txt").read_text(), "simulation": settings}
    passed = True
    for peer in ("server", "client0", "client1"):
        data = check_peer(folder/(peer+".log"), settings, peer == "server")
        result[peer] = data
        for i in range(4):
            row = data[str(i)]
            print(peer, i, row["exit"], "pass" if row["passed"] else "failed",
                  "close sample" if row["close_sample"] else "review sample gap")
            passed &= row["passed"]
    (folder/"network-review.json").write_text(json.dumps(result, indent=2))
    sys.exit(0 if passed else 1)
