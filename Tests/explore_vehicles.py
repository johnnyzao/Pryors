"""Explore a paired TestZone drive under a seeded vehicle, frame cap and network delay."""
import os
from pathlib import Path
import re
import runpy
import socket
import subprocess


ROOT = Path(__file__).resolve().parents[1]
ROAD = ROOT / ".agents/skills/pryors-driving-tests/scripts/road.py"
GARAGE = ROOT / "Source/Pryors/Gameplay/Vehicles/PryorsCar.h"


def scenario(seed):
    header = GARAGE.read_text(encoding="utf-8-sig")
    cars = re.search(r"GarageCars\[\]\s*=\s*\{([\d,\s]+)\}", header)
    if not cars:
        raise RuntimeError("Cannot determine the active garage IDs")
    models = [int(i) for i in cars[1].split(",") if i.strip()]
    # Consecutive seeds cover the garage, then rotate each model through all nine profiles.
    cycle, index = divmod(seed, len(models))
    lag = (0, 75, 150)[(index + cycle) % 3]
    fps = (60, 30, 120)[(index + cycle // 3) % 3]
    return models[index], lag, fps


def verify(path, model, code, record):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if "PRYORS_TEST FAIL" in text:
        raise AssertionError(f"Drive failed for garage ID {model}, see {path.name}")
    if code:
        if "Timed out" in text:
            raise TimeoutError("Walkthrough timed out before both peers finished")
        raise RuntimeError(f"Walkthrough exited with {code}, see {path.name}")

    peers = {}
    for role in ("host", "client"):
        if len(re.findall(rf"^{role} PRYORS_TEST PASS\b", text, re.M)) != 1:
            raise TimeoutError(f"Expected one verdict for {role}")
        values = {}
        for event in ("turn", "stop"):
            matches = re.findall(
                rf"^{role} .*?PRYORS_CHECK road={model} event={event} "
                r"t=[\d.]+ v=([-\d.]+).*? yaw=([-\d.]+)", text, re.M)
            if len(matches) != 1:
                raise TimeoutError(f"Missing or ambiguous {role} {event} for ID {model}")
            speed, yaw = map(float, matches[0])
            # Native thresholds use unrounded values. Logs round speed and heading.
            if event == "turn":
                if yaw < .5 or speed < 100:
                    raise AssertionError(f"{role} did not turn right at speed ({yaw=}, {speed=})")
                values["turn_deg"] = yaw
            else:
                if not -1 <= speed <= 10:
                    raise AssertionError(f"{role} did not stop ({speed=} cm/s)")
                values["stop_cm_s"] = speed
        peers[role] = values
    record("check", name="road_peers", model=model, **peers)

    local = re.findall(r"^client .*?PRYORS_CHECK local=turn t=[\d.]+ v=([-\d.]+).*? yaw=([-\d.]+)", text, re.M)
    if len(local) != 1:
        raise TimeoutError("Expected one predicted turn")
    speed, heading = map(float, local[0])
    if speed < 100 or heading < .5:
        raise AssertionError(f"Driver prediction did not turn right at speed ({heading=}, {speed=})")
    parse = runpy.run_path(str(ROAD))["parse"]
    try:
        metrics = parse(path)
    except (ValueError, KeyError) as exc:
        raise TimeoutError(f"Invalid paired driving evidence: {exc}") from exc
    if metrics["id"] != model or metrics["mean_cm"] > metrics["peak_cm"]:
        raise TimeoutError("Inconsistent driving telemetry")
    record("check", name="road_prediction", turn_deg=heading, **metrics)


def run(seed, folder, record):
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise RuntimeError("Vehicle exploration requires a two-instance RunTest reservation")
    model, lag, fps = scenario(seed)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    path = folder / "road.log"
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               "Tests/Walkthrough.ps1", "-Scenario", "Coast", "-Pair", "-NoCapture",
               "-Port", str(port), "-LagMs", str(lag), "-Fps", str(fps),
               "-Extra", f"-RoadInput={model} -RoadLatency"]
    record("fixture", map="TestZone", driver="client", model=model, fps_cap=fps,
           added_rtt_ms=2 * lag, command=command, log=path.name)
    # Walkthrough bounds startup and play time and owns cleanup of both engine processes.
    with path.open("xb") as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    verify(path, model, result.returncode, record)
