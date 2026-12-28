"""TestZone integration test using the real menu and viewport."""
import math
import re
import tempfile
import time
import open_bay as b
from dock09_shop import key, state, send
from simulation import check

# Same posts as FPryorsBlock::Spawn, in bot order.
POSTS = [(-1950, y) for y in (2970, 3530, 4090)] + [(-1000, y) for y in (2690, 3250, 3810, 4370)] + \
        [(-50, y) for y in (2970, 3530, 4090)] + [(850, y) for y in (3250, 3810)]

def garage():
    """IDs of the cars the TestZone desk sells, in the order of its cards."""
    source = (b.Path(__file__).resolve().parents[1] / "Source/Pryors/Gameplay/Vehicles/PryorsCar.h").read_text(encoding="utf-8")
    variants = {n: int(v) for n, v in re.findall(r"(\w+)=(\d+)", source)}
    listed = re.search(r"GarageCars\[[^]]*\]\s*=?\s*\{([^}]*)\}", source)[1]
    return [int(n) if n.isdigit() else variants[n] for n in re.findall(r"\w+", listed)]

KIT = "PRYORS_ALPHA kit .*pack=11 equipment=3 armor=100"

def roaming():
    """Every bot wears a full vest, moves and stays inside its own circle."""
    travel = [set() for _ in POSTS]
    for _ in range(14):
        line = check("vests=12 ", 5)
        bots = [tuple(map(int, p)) for p in re.findall(r"\[(-?\d+),(-?\d+),-?\d+:\d\]", line)]
        assert len(bots) == len(POSTS), line
        for seen, (x, y), home in zip(travel, bots, POSTS):
            assert math.dist((x, y), home) < 260, (home, x, y)
            seen.add((x, y))
        time.sleep(.5)
    for seen, home in zip(travel, POSTS):
        assert max(math.dist(a, c) for a in seen for c in seen) > 60, (home, seen)

def run():
    b.start("thief", "/Game/Pryors/Maps/Menu", "-multiprocess", "-PryorsBlockTest", "-DockShopTest", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", render=True)
    b.wait("thief", "PRYORS_TESTZONE bots=12 cars=2 rig=2", 120)
    state("view=0 .*slots=0 .*pos=-5120,0", 30)
    # Opened from the menu, TestZone starts with the Alpha-Tester equipment.
    b.wait("thief", KIT)
    state("empty=0")
    b.frame("entrada")
    send("shop equipment")
    state("view=1 ")
    b.frame("equipamento")
    send("shop click 2")
    state(r"view=1 .*slots=1 order=\[2\] selected=2")
    send("shop click 1")
    state(r"view=1 .*slots=2 order=\[21\] selected=1")
    key("Escape")
    send("tap bag")
    state("view=0 .*cursor=1")
    b.frame("mochila")
    key("Escape")
    state("view=0 .*cursor=0")
    cars = garage()
    # Each new order retires this player's empty delivery, freeing the central bay.
    for model in range(5):
        send("shop cars")
        state("view=3 ")
        if not model:
            b.frame("carros")
        for _ in range(model):
            key("Right")
            send("shop key LeftShift")
        key("Enter")
        b.wait("thief", f"PRYORS_TESTZONE car={cars[model]} bay=3", 15)
        state("view=0 ")
    b.frame("entrega")
    latest = next(line for line in reversed(b.tail("thief")) if "PRYORS_TESTZONE_STATE " in line)
    assert " cars=3 " in latest, latest
    send("shop clear")
    send("shop cars")
    key("Enter")
    state("view=0 ")
    send("walk on")
    state(r"pos=-2[56]\d\d,", 18)
    send("walk off")
    send("car on")
    send("car off")
    check("ride=1", 6)
    b.frame("volante")
    send("shop restart")
    state("view=0 .*slots=0 .*empty=0")
    send("block flight")
    b.wait("thief", "PRYORS_BLOCK Noclip .*Point")
    send("walk on")
    state(r"pos=-?[0-9]{1,3},0|pos=[1-9][0-9]{3},0", 4)
    send("walk off")
    send("block flight")
    send("shop targets")
    state("pos=-3250,3530")
    b.frame("bots")
    roaming()
    send("testzone reset-bot")
    check(r"falls=1 .*:1\]", 5)
    check(r"falls=1 .*vests=12 (?!.*:1\])", 12)
    key("BackSpace")
    b.wait("thief","PRYORS_BLOCK menu_return=1")
    assert not (b.folder / "thief.cmd.base").exists(), "TestZone wrote the vault"
    print("PASS TestZone")

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="testzone-",dir=b.OUTPUT) as tmp:
        b.folder=b.Path(tmp)
        if b.args.capture:
            b.args.capture.mkdir(parents=True,exist_ok=True)
        try:
            run()
        except BaseException:
            print([s for s in b.tail("thief") if "PRYORS_" in s or "Error:" in s][-7:])
            raise
        finally:
            for proc in b.sessions.values():
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(40)

