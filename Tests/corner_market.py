"""Use TestZone input to enter the corner shop, loot it and check refill.

python Tools/RunTest.py -n 1 -- Tests/corner_market.py --development
"""
import hashlib
import re
import time
import uuid

import heist_network as h
import open_bay as bay
from furniture_capture import capture_shot

h.bay = bay
WHO = "market"
PATTERN = re.compile(r"GROCER_CHECK x=(-?\d+) y=(-?\d+) z=(-?\d+) count=(\d+) full=(\d+) open=(\d+) stock=(\d+) bottles=(\d+)")


def send(command, seconds=.6):
    bay.send(WHO, command, seconds)


def log():
    return (bay.folder / "market.log").read_text(encoding="utf-8", errors="replace")


def state():
    # The probe deliberately ignores an unchanged command file.
    cmd = bay.folder / f"{WHO}.cmd"
    if cmd.is_file() and cmd.read_text() == "grocer state":
        send("grocer poll", .45)
    previous = log().count("GROCER_CHECK")
    send("grocer state", .25)
    for _ in range(80):
        found = PATTERN.findall(log())
        if len(found) > previous:
            row = tuple(map(int, found[-1]))
            print("GROCER", row, flush=True)
            return row
        time.sleep(.15)
    raise TimeoutError("Missing new shop state")


def shot(name):
    capture_shot(bay.folder, WHO, bay.send, name)


def position(name, record=True):
    send("grocer " + name, 1.2)
    if record:
        shot(name)


def check_refill(bottles):
    position("exit", False)
    restored = state()
    # Only the visited shelf rotates. The second shelf keeps its own set.
    assert restored[3:] == (6, 5, 0, 20, bottles), restored


def run():
    h.start_checked(WHO, "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0", "-HeistTest", "-PryorsFieldTest",
                    "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite", render=True)
    proc = bay.sessions[WHO]
    with proc.pryors_module.open("rb") as file:
        print(proc.pryors_module, hashlib.file_digest(file,"sha256").hexdigest(), flush=True)
    bay.wait(WHO, "PRYORS_TESTZONE town furniture=", 360)
    time.sleep(2)
    position("street")
    initial = state()
    assert abs(initial[0]-60) < 40 and abs(initial[1]-1080) < 40, initial
    assert initial[3:] == (6, 5, 0, 20, 8), initial
    position("entry")
    send("walk on", 1.25)
    try:
        deadline = time.monotonic() + 8
        while state()[1] > 355 and time.monotonic() < deadline:
            time.sleep(.25)
    finally:
        send("walk off", .7)
    walked = state()
    shot("walk")
    assert abs(walked[0]) < 95 and walked[1] < 380 and 70 < walked[2] < 130, walked
    for name in ("aisle", "return", "cold"):
        position(name)
    # The starter pockets do not hold both runs. The shared supplies probe equips
    # a duffel in this isolated game, leaving both real shelves untouched.
    send("field 1 supply 21", 1.2)
    assert "PRYORS_FIELD_PROBE seq=1 ok=1" in log(), "Test duffel unavailable"
    for name, bottles in (("shelf", 6), ("shelf2", 8)):
        position(name)
        if name == "shelf":
            # Ten stacks split 4/3/3. A tap must stop before the next batch.
            for remaining in (16, 13, 10):
                send("tap use", 1.4)
                after = state()
                # Slow rendered frames can leave a batch in progress at the first sample.
                for _ in range(6):
                    if after[6] <= remaining:
                        break
                    after = state()
                assert after[6] == remaining, after
                if remaining == 16:
                    shot(name+"-collect")
        else:
            send("use on", 2.45)
            send("use off", .5)
            after = state()
        shot(name+"-cleared")
        assert after[3:] == (6, 4, 1, 10, 3), after
        check_refill(bottles)
    for name in ("till", "fridge", "atm"):
        position(name)
        # TestZone locks can take up to five seconds.
        send("use on", 6)
        send("use off", 2)
        result = state()
        shot(name+"-open")
        assert result[5] > 0, (name, result)
        send("tap use")
        check_refill(8)
    errors = [line for line in log().splitlines() if re.search("CornerMarket|MarketBottle|CornerStock|M_CM_",line,re.I)
              and re.search("missing usage flag|Default Material will be used|Failed to compile Material|Failed to load|Error:|Can't find",line,re.I)]
    assert not errors, errors[:5]
    print("PASS TestZone corner market. Door, shelf, till, fridge, cash machine, refill.", bay.folder, flush=True)


if __name__ == "__main__":
    bay.folder = bay.OUTPUT / ("corner-market-" + uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print(bay.folder, flush=True)
    try:
        run()
    finally:
        for game in bay.sessions.values():
            if game.poll() is None:
                game.terminate()
            game.wait(30)
