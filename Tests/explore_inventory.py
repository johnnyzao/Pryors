"""Explore item transfers and persistence across a close and reopen in H1."""
from contextlib import contextmanager
import math
import random
import socket
import sys
import time


@contextmanager
def house(folder, record):
    # open_bay parses its command line at import time.
    original = sys.argv
    try:
        sys.argv = [original[0], "--development"]
        import open_bay as bay
        import heist_network as h
    finally:
        sys.argv = original
    h.bay = bay
    bay.folder = folder
    with socket.socket(type=socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = "/Game/Pryors/Maps/PortoGaia?listen?Profile=0"
    record("fixture", map=url, port=port, full_houses=True, profile="fresh", render="offscreen")
    try:
        h.start_checked(h.A, url, f"-port={port}", "-MULTIHOME=127.0.0.1", "-HeistTest",
                        "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite", render=True)
        proc = bay.sessions[h.A]
        record("development", module=proc.pryors_module.name, pid=proc.pid)
        bay.wait(h.A, "job=0 players=1 ", 240)
        first = h.until(h.A, lambda s: s["ready"] == "1" and "box2" in s, "H1 ready", 60)
        yield Visit(h, first, record)
        record("quit")
        bay.send(h.A, "quit now")
        if proc.wait(40):
            raise RuntimeError("Unreal did not exit cleanly")
        with (folder / f"{h.A}.log").open(encoding="utf-8", errors="replace") as log:
            if any("Fatal error:" in line or "Ensure condition failed" in line for line in log):
                raise RuntimeError("Unreal reported an error")
    finally:
        proc = bay.sessions.pop(h.A, None)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(30)


class Visit:
    def __init__(self, h, first, record):
        self.h, self.record = h, record
        self.pid = int(first["pid"])
        self.pack = h.items(first)  # Keep the actual starting ammunition.
        self.boxes = [h.items(first, f"box{i}") for i in range(3)]
        record("baseline", pack=self.pack, boxes=self.boxes, locks=first["locks"])
        if first["locks"] != "000" or h.totals(self.pack)[h.PICK] or not all(self.boxes):
            raise TimeoutError("Expected stocked H1 and a fresh character without lockpicks")

    def command(self, op="read", value=0):
        if op != "read":
            self.record("input", op=op, value=value)
        try:
            return self.h.command(self.h.A, op, value)
        except AssertionError as error:
            if self.h.bay.sessions[self.h.A].poll() is not None:
                raise RuntimeError("Unreal exited during an input") from error
            raise TimeoutError(f"Probe could not deliver {op} {value}: {error}") from error

    def wait(self, predicate, label, timeout=15):
        deadline = time.monotonic() + timeout
        while True:
            state = self.command()
            if predicate(state):
                return state
            if time.monotonic() >= deadline:
                self.record("observed", step=label, state=state)
                raise TimeoutError(label)

    def place(self, index):
        # Use the same authored coordinates and shoulder-camera correction as heist_network.
        spot, x, y = (("drawer", -800, 77320), ("left", -200, 77500), ("safe", -800, 77680))[index]
        self.record("fixture", position=spot, site=0)
        self.h.command(self.h.A, spot, self.pid)
        state = self.wait(lambda s: math.hypot(int(s["x"])-x, int(s["y"])-y) < 180
                          and 480 <= int(s["z"]) <= 515, "H1 placement")
        yaw = round(math.degrees(math.atan2(y-int(state["y"]), x-int(state["x"]))))
        for offset in (0, -15, 15, -30, 30, -45, 45):
            angle = (yaw + offset) % 360
            self.record("fixture", look=angle)
            self.h.command(self.h.A, "look", angle)
            if int(self.command()["near"]) == index:
                return
        raise TimeoutError(f"Could not target {spot}")

    def verify(self, name, state, expected, **details):
        h = self.h
        pack = h.items(state)
        boxes = [h.items(state, f"box{i}") for i in range(3)]
        self.record("observed", seq=state["seq"], pack=pack, boxes=boxes, locks=state["locks"])
        h.check(h.totals(pack) == expected, name, "pack mismatch", pack, expected)
        h.check(boxes == self.boxes, name, "server stock mismatch", boxes, self.boxes)
        h.check(h.items(state, f"bag{self.pid}") == pack, name, "owner and server disagree")
        if state["mode"] == "2":
            h.check(h.items(state, "ext") == boxes[self.index], name, "visible stock mismatch")
        self.pack = pack
        self.record("check", name=name, seq=state["seq"], **details)

    def open(self, index, name, consume=False):
        self.index = index
        self.place(index)
        expected = self.h.totals(self.pack)
        if consume:
            expected.subtract({self.h.PICK: 1})
        before = self.command("use", 1)
        try:
            if consume:
                # The safe can already be unlocked while the contents are still hidden.
                # Measure the first server observation, independently of item reveal.
                def unlocked(s):
                    self.h.check(self.h.items(s, f"box{index}") == self.boxes[index],
                                 "safe stock changed before pickup", s)
                    return s["locks"][index] == "1" or s["mode"] == "2"

                opened = before if unlocked(before) else self.wait(unlocked, "waiting for safe unlock", 45)
                duration = float(opened["time"]) - float(before["time"])
                self.record("unlock", seq=opened["seq"], seconds=duration, locks=opened["locks"])
                self.h.check(duration >= 4.5, "safe opened early", duration)
            # The UI can reveal items gradually. A change to authoritative stock
            # before any click is already a rule failure, even if the UI never settles.
            def visible(s):
                self.h.check(self.h.items(s, f"box{index}") == self.boxes[index],
                             "stock changed before pickup", s)
                return s["mode"] == "2" and self.h.items(s, "ext") == self.boxes[index]

            state = self.wait(visible, "waiting for all stacks to appear", 45)
        finally:
            self.command("use", 0)
        self.h.check(state["locks"][index] == "1", "inventory opened without unlocking")
        elapsed = float(state["time"]) - float(before["time"])
        self.verify(name, state, expected, container=index, visible_after_s=elapsed)

    def take(self, row, name="stack_transfer"):
        uid, kind, count, _ = row
        time.sleep(self.h.LANDING)
        self.command("down", uid)
        self.command("up", uid)
        self.boxes[self.index].remove(row)
        expected = self.h.totals(self.pack)
        expected[kind] += count
        state = self.wait(lambda s: row not in self.h.items(s, "ext"), "waiting for click transfer")
        self.verify(name, state, expected, item=uid, kind=kind, units=count)

    def close(self):
        self.command("close")
        self.wait(lambda s: s["mode"] == "0", "waiting for inventory close")


def run(seed, folder, record):
    rng = random.Random(seed)
    with house(folder, record) as visit:
        index = rng.choice((0, 1))
        visit.open(index, "inventory_open")
        stock = visit.boxes[index]
        if len(stock) < 2:
            raise TimeoutError("Partial pickup requires two distinct stacks")
        visit.take(rng.choice(stock))
        visit.close()
        visit.open(index, "inventory_reopen")
        visit.take(rng.choice(stock))
        visit.close()
        visit.verify("inventory_closed", visit.command(), visit.h.totals(visit.pack))
