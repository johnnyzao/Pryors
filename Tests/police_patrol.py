"""Three local peers, autonomous city patrol and surrender. Run via Tools/RunTest.py -n 3."""
import math
from pathlib import Path
import re
import tempfile
import time

from police_custody import bay, connect, peer, step


def sample(name, delay=.2):
    state = step(name, delay)
    prefix = f"POLICE_PATROL step=custody-{name} "
    line = next((row for row in reversed(bay.tail("police")) if prefix in row), "")
    assert line, (prefix, state)
    data = {k:float(v) for k,v in re.findall(r"(\w+)=(-?\d+(?:\.\d+)?)", line)}
    return {**state, **data}


def observe(prefix, accepts, seconds=30):
    end = time.monotonic() + seconds
    i = 0
    while time.monotonic() < end:
        state = sample(f"{prefix}{i}")
        if accepts(state):
            print(prefix, state, flush=True)
            return state
        i += 1
    raise AssertionError((prefix, state))


def exercise(city):
    connect("-PryorsPatrolTest", city=city)
    peer("police", units=4)
    first = sample("initial")
    moved = observe("walking", lambda s: math.hypot(s["x"]-first["x"],s["y"]-first["y"]) > 80)
    assert moved["phase"] == first["phase"] == 0
    staged = sample("street1")
    assert 500 < staged["range"] < 1000, staged
    peer("thief", can=1, wanted=0)
    # The first snapshot may still precede the move into replication range.
    end = time.monotonic() + 10
    while True:
        guest = peer("thief", surrendered=0)
        if guest["units"] or time.monotonic() >= end:
            break
        time.sleep(.1)
    assert guest["units"] > 0, guest
    if bay.args.capture:
        bay.frame("Patrol")
    quiet = sample("peaceful")
    assert quiet["phase"] == quiet["out"] == quiet["down"] == 0, quiet
    sample("call")
    reported = observe("reported", lambda s: s["phase"] == 1 and s["goal"] < 200)
    assert not reported["wanted"] and not reported["down"]
    bay.send("thief","surrender on",.1)
    caught = observe("cuffed", lambda s: s["linked"] == 1)
    assert caught["range"] <= 260 and caught["down"] and not caught["surrendered"], caught
    assert caught["until"] > caught["now"] and not caught["officer"]
    peer("thief", custody=1, surrendered=0)
    bay.send("thief","surrender off")
    settled = observe("booking", lambda s: s["out"] == 1, 90)
    assert settled["now"] >= caught["until"] and not settled["arrests"] and not settled["funds"], settled
    peer("thief", custody=0)
    bay.wait("thief", "job=0 .*out=0 ", 90)
    sample("street2")
    sample("wanted")
    pursuit = observe("pursuit",lambda s: s["phase"] == 2)
    assert pursuit["wanted"] == 1, pursuit
    away = sample("stageaway")
    assert away["range"] > 3200 and away["wanted"] == 1, away
    lost = observe("lost",lambda s: s["phase"] == 3)
    assert lost["goal"] > 2500, lost
    observe("resumed",lambda s: s["phase"] == 0)
    sample("street3")
    observe("reacquired",lambda s: s["phase"] == 2)
    captured = observe("captured",lambda s: s["out"] == 1)
    assert not captured["wanted"] and not captured["arrests"] and not captured["funds"], captured
    print("PASS",city,"patrolling, peer visibility, report, surrender, booking, pursuit, no human payout")


if __name__ == "__main__":
    import os
    city = os.environ.get("PRYORS_PATROL_CITY","PortoGaia")
    assert city in ("PortoGaia","Marina")
    bay.folder = Path(tempfile.mkdtemp(prefix="police-patrol-", dir=bay.OUTPUT))
    print(bay.folder, flush=True)
    if bay.args.capture:
        bay.args.capture.mkdir(parents=True,exist_ok=True)
    try:
        exercise(city)
    finally:
        for process in bay.sessions.values():
            if process.poll() is None:
                process.terminate()
                process.wait(30)
