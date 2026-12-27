"""Drive the enlarged TestZone shop with normal input.
python Tools/RunTest.py -n 1 -- Tests/market_hall.py --development
"""
from collections import namedtuple
import re
import time
import uuid

import heist_network as h
import open_bay as bay
from furniture_capture import capture_shot

h.bay = bay
WHO = "hall"
Row = namedtuple("Row", "x y z stock slot kind bag value tills cash open")
PATTERN = re.compile("HALL_CHECK " + " ".join(field + r"=(-?\d+)" for field in Row._fields))


def send(command, seconds=.55):
    bay.send(WHO, command, seconds)


def log():
    return (bay.folder / "hall.log").read_text(encoding="utf-8", errors="replace")


def state():
    # The probe deliberately ignores an unchanged command file.
    cmd = bay.folder / f"{WHO}.cmd"
    if cmd.is_file() and cmd.read_text() == "mart state":
        send("mart poll", .45)
    previous = log().count("HALL_CHECK")
    send("mart state", .25)
    for _ in range(90):
        rows = PATTERN.findall(log())
        if len(rows) > previous:
            row = Row(*map(int, rows[-1]))
            print(row, flush=True)
            return row
        time.sleep(.15)
    raise TimeoutError("Missing new Market Hall state")


def shot(name):
    capture_shot(bay.folder, WHO, bay.send, name)


def visit(name, capture=True):
    send("mart " + name, 1.5)
    if capture:
        shot(name)


def take(name, target, expected, problems):
    # Re-aim from the current spring arm position as the third-person camera settles.
    for _ in range(9):
        send("mart seek" + str(target), .35)
        before = state()
        if before.slot == target:
            break
    shot(name)
    if before.slot < 0:
        problems.append((name, "no target", before))
        return
    send("tap use", .85)
    after = state()
    shot(name + "-taken")
    if (before.stock != expected or before.slot != target or after.stock != before.stock-1 or
            after.bag != before.bag+1 or after.value <= before.value or after.slot == before.slot):
        problems.append((name, target, before, after))


def run():
    h.start_checked(WHO, "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0", "-HeistTest",
                    "-CornerMarketReview", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite", render=True)
    print(bay.sessions[WHO].pryors_module, flush=True)
    bay.wait(WHO, "PRYORS_TESTZONE town furniture=", 360)
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        contents = log()
        if "MARKET_HALL displays=" in contents and "CORNER_MARKET arrival" in contents:
            break
        time.sleep(.25)
    else:
        raise TimeoutError("The TestZone did not build the hall and place the visitor")
    time.sleep(2)
    row = state()
    shot("street")
    assert abs(row.y+2970) < 70 and row.stock == 5198 and row.tills == 3 and row.cash == 2, row
    problems = []
    visit("door")
    send("walk on", 1.2)
    try:
        until = time.monotonic() + 10
        while state().y < -1280 and time.monotonic() < until:
            time.sleep(.15)
    finally:
        send("walk off", .6)
    row = state()
    shot("walk")
    if abs(row.x) > 160 or row.y <= -1410 or not 72 < row.z < 132:
        problems.append(("walk", row))
    for name in ("inside", "cross", "return"):
        visit(name)
    # Check depth twice on exactly the same shelf, plus cold drinks, window and two kinds of produce.
    for name, target in [("bay", 49*64+35), ("behind", 49*64+43), ("cold", 7*64+36),
                         ("window", 74*64+3*32+20), ("fruit", 74*64+6*32+1),
                         ("produce", 74*64+6*32+5*27+4)]:
        if name != "behind":
            visit(name, False)
        take(name, target, row.stock, problems)
        row = state()
    send("tap bag", 1)
    shot("groceries")
    send("tap bag", .7)
    for name in ("till", "atm"):
        visit(name)
        send("use on", 6)
        send("use off", 1.5)
        row = state()
        shot(name + "-open")
        if not row.open:
            problems.append((name, row))
        else:
            send("tap use", 1)
        visit("street", False)
    errors = [line for line in log().splitlines() if re.search(r"CornerMarket|MarketGoods|M_CM_|T_Field_1[56]\d", line, re.I)
              and re.search("missing usage flag|Default Material|Failed to compile Material|Failed to load|Error:|Can't find",line,re.I)]
    assert not errors, errors[:5]
    assert not problems, problems
    assert row.stock == 5192 and row.bag == 6, row
    print("PASS Market Hall. Walk, 6 individual goods including a second depth, backpack, register and ATM.", bay.folder, flush=True)


if __name__ == "__main__":
    bay.folder = bay.OUTPUT / ("market-hall-" + uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print(bay.folder, flush=True)
    try:
        run()
    finally:
        for game in bay.sessions.values():
            if game.poll() is None:
                game.terminate()
            game.wait(30)
