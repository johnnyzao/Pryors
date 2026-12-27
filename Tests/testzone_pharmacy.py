"""Walk into the TestZone hall and loot the eight fixture types with real input.
python Tools/RunTest.py -n 1 -- Tests/testzone_pharmacy.py --development --capture output/pharmacy-gaia-02/qa/play
"""
from collections import Counter
import re
import time
from pathlib import Path
import open_bay as bay
import heist_network as h
from furniture_capture import capture_shot

h.bay = bay
WHO = "pharmacy"
assert bay.args.development and bay.args.capture
bay.folder = Path(bay.args.capture)
bay.folder.mkdir(parents=True, exist_ok=True)
log = bay.folder / (WHO + ".log")


def send(text, delay=.55):
    bay.send(WHO, text, delay)


def shot(label):
    capture_shot(bay.folder, WHO, bay.send, label)


def recent(pos):
    with log.open("rb") as f:
        f.seek(pos)
        return f.read().decode("utf-8", "replace")


def state():
    pos = log.stat().st_size
    send("pharmacy state")
    for _ in range(50):
        text = recent(pos)
        found = re.search(r"PHARMACY_HALL x=(-?\d+) y=(-?\d+) z=(-?\d+) stocked=(\d+) opened=(\d+) items=(\d+) shown=(\d+)", text)
        if found:
            print(found.group(), flush=True)
            fixtures = {(int(m), float(x), float(y)): (int(n), int(s), int(v)) for m, x, y, n, s, v in
                        re.findall(r"PHARMACY_OBJECT model=(\d+) x=([-\d.]+) y=([-\d.]+) items=(\d+) state=(\d+) shown=(\d+)", text)}
            return tuple(map(int, found.groups())), fixtures
        time.sleep(.2)
    raise RuntimeError("No current pharmacy fixture observation")


def play():
    assert (bay.ROOT / "Content/Pryors/Environments/Pharmacy/SM_PharmacyHall.uasset").exists()
    h.start_checked(WHO, "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0",
                    "-HeistTest", "-PryorsFieldTest", "-PharmacyReview", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite", render=True)
    until = time.monotonic() + 420
    while True:
        text = recent(0) if log.exists() else ""
        if "PHARMACY_REVIEW facing" in text and "PRYORS_TESTZONE town furniture=" in text:
            break
        if time.monotonic() > until or bay.sessions[WHO].poll() is not None:
            raise RuntimeError("The TestZone did not finish loading the pharmacy and town furniture")
        time.sleep(1)
    time.sleep(3)
    shot("Street")
    start, stock = state()
    send("pharmacy entry", 1.2)
    shot("Entrance")
    send("walk on", 1.38)
    send("walk off", .8)
    entered, _ = state()
    if entered[1] < -1320:
        send("walk on", .8)
        send("walk off", .8)
        entered, _ = state()
    shot("Crossed")
    send("pharmacy counter", 1.4)
    shot("Interior")
    send("pharmacy back", 1.3)
    shot("Exit")
    failures = []
    before = stock
    for target, label, model, hold in [("cabinet", "Cabinet", 17, 3.5), ("till", "Till", 9, 4.8),
                                      ("window", "Glass", 11, 6), ("goods", "CounterStock", 36, 4),
                                      ("shelf", "Shelf", 10, 7), ("cart", "Cart", 18, 4),
                                      ("file", "File", 15, 4), ("drawers", "Drawers", 0, 4)]:
        send("pharmacy " + target, 1.3)
        shot(label)
        if model == 36:
            state()
        pos = log.stat().st_size
        send("use on", hold)
        send("use off", 2.5)
        shot(label + "Loot")
        _, after = state()
        changed = [(key, before[key], row) for key, row in after.items() if before[key] != row]
        print(target, changed, flush=True)
        if not any(key[0] == model and (row[0] == row[2] == 0 if model in (36, 10) else row[1])
                   for key, old, row in changed):
            failures.append((target, changed))
        if model == 11:
            # One stack of pills from the open case. Leave room for both full sweeps.
            send("field 1 press external 5 left", 1.8)
            shot("GlassTransfer")
            _, reduced = state()
            changes = [(key, after[key], row) for key, row in reduced.items() if after[key] != row]
            print("glass transfer", changes, flush=True)
            if not any(key[0] == 11 and row[0] == row[2] == 7 for key, old, row in changes):
                failures.append(("glass transfer", changes))
            after = reduced
        before = after
        modes = re.findall(r"MouseCaptureMode Changed, \w+ -> (\w+)", recent(pos))
        if modes and modes[-1] == "CaptureDuringMouseDown":
            send("tap use", 1)
        if model == 11:
            shot("GlassAfter")
    send("pharmacy street", 1)
    time.sleep(4)
    _, revisit = state()
    assert revisit == before, "Stock changed after leaving"
    bad = [line for line in recent(0).splitlines() if ("Pharmacy" in line or "pharmacy" in line) and
           any(s in line for s in ("Failed to compile", "Default Material will be used", "missing usage flag",
                                   "Failed to find", "Couldn't find file", "Failed to load"))]
    assert not bad, bad[:6]
    assert start[3:] == (88, 0, 788, 732), start
    assert Counter(key[0] for key in stock) == {0: 4, 9: 5, 10: 24, 11: 24, 15: 4, 17: 20, 18: 2, 36: 5}
    assert all(n == shown for (model, _, _), (n, _, shown) in stock.items() if model in (10, 11, 17, 36))
    assert abs(start[0]-255) < 60 and abs(start[1]+2370) < 60, start
    assert -1320 < entered[1] < -250 and abs(entered[0]) < 70 and 70 < entered[2] < 140, entered
    assert not failures, failures
    print("PASS pharmacy hall, walk-in, 88 fixtures and all eight interactions", bay.folder)


if __name__ == "__main__":
    try:
        play()
    finally:
        for proc in bay.sessions.values():
            if proc.poll() is None:
                proc.terminate()
            proc.wait(30)
