"""Run with python -B Tools/RunTest.py -n 3 -- Tests/police_custody.py --development."""
from pathlib import Path
import re
import tempfile
import time

import open_bay as bay


def step(name, delay=.15):
    """Use a unique acknowledgement so an earlier state can never satisfy a poll."""
    bay.send("police", "pursuit custody-" + name, delay)
    row = bay.wait("police", f"PRYORS_CUSTODY step=custody-{name} ")
    return {key: float(value) for key, value in re.findall(r"(\w+)=(-?\d+(?:\.\d+)?)", row)}


def replicated(deadline):
    expected = f"until={deadline:.6f} down={int(deadline > 0)}"
    end = time.monotonic() + 15
    latest = ""
    while time.monotonic() < end:
        latest = next((s for s in reversed(bay.tail("thief")) if "PRYORS_CUSTODY_PEER " in s), "")
        if expected in latest:
            return
        time.sleep(.1)
    raise AssertionError((expected, latest))


def pending(state, deadline):
    assert state["until"] == deadline and state["down"] == state["officer"] == 1, state
    assert state["funds"] == state["arrests"] == state["out"] == state["wanted"] == 0, state


def cuff(name):
    state = step(name)
    deadline = state["until"]
    assert abs(deadline - state["now"] - 15) < .001, state
    pending(state, deadline)
    replicated(deadline)
    return deadline


def peer(who, **expected):
    end = time.monotonic() + 25
    state = {}
    while time.monotonic() < end:
        line = next((row for row in reversed(bay.tail(who)) if "POLICE_PEER " in row), "")
        state = {k:int(v) for k,v in re.findall(r"(\w+)=(-?\d+)", line)}
        if all(state.get(k) == v for k,v in expected.items()):
            return state
        time.sleep(.15)
    raise AssertionError((who, expected, state))


def connect(*extra, city="PortoGaia"):
    flags = (*bay.CITY_FLAGS, "-PryorsWantedTest", "-PryorsCustodyTest", *extra)
    bay.start("police", f"/Game/Pryors/Maps/{city}?listen?Profile=1", "-PryorsPolice",
              f"-port={bay.args.port}", "-MULTIHOME=127.0.0.1", *flags,
              render=bool(bay.args.capture and "-PryorsCustodyPose" in extra))
    bay.wait("police", "job=1 ", 240)
    bay.start("civil", bay.endpoint + "?Profile=2", *flags)
    bay.wait("civil", "job=2 ", 240)
    bay.start("thief", bay.endpoint + "?Profile=0", *flags, render=bool(bay.args.capture))
    bay.wait("thief", "job=0 .*wanted=0 ", 240)
    for who in ("police","civil","thief"):
        peer(who, ready=1)
    bay.wait("police", "PRYORS_PURSUIT points=0 ", 60)


def stage(name):
    record = step("stage"+name, .5)
    assert 95 < record["range"] < 210, record
    peer("thief", can=1, down=0)


def hands_up(raised):
    """Measure the final skeleton at both ends of the connection, including the draw on release."""
    for who, local in (("thief", 1), ("police", 0)):
        phase = "held=1 lift=1.000 " if raised else "held=0 lift=0.000 .*done=1"
        line = bay.wait(who, f"PRYORS_SURRENDER local={local} {phase}", 15)
        pose = {k:float(v) for k,v in re.findall(r"(\w+)=(-?\d+(?:\.\d+)?)", line)}
        if raised:
            assert min(pose["left"], pose["right"]) > 3, pose
            assert min(pose["palmL"], pose["palmR"]) > .75 and not pose["gun"], pose
        else:
            assert max(pose["left"], pose["right"]) < 0, pose


def exercise():
    options = ["-PryorsCustodyPose"]
    if bay.args.capture:
        skin = bay.folder / "skin"
        skin.mkdir()
        options.extend((f"-CustodySkin={skin}", "-PoseDrawn", "-PoseFullSkin"))
    connect(*options)
    desk = step("desk")
    assert desk["kit"] == desk["duty"] == 0, desk
    bay.use("police")
    kit = step("kit", .6)
    assert kit["kit"] == 1 and kit["duty"] == 0, kit
    bay.use("police")
    uniform = step("uniform", .6)
    assert uniform["kit"] == uniform["duty"] == 1, uniform
    step("leave")
    initial = step("dispatch")
    bay.wait("police", "PRYORS_DISPATCH latest=1 restored=1 cleared=1")
    assert initial["ready"] == 1 and initial["funds"] == initial["arrests"] == 0, initial
    stage("first")
    for who in ("police","civil"):
        bay.send(who,"surrender on")
        bay.send(who,"surrender off")
        peer(who, can=0, surrendered=0)
    bay.send("thief","surrender on")
    ready = peer("thief", surrendered=1, wanted=0)
    assert step("consent")["surrendered"] == 1
    hands_up(True)
    bay.frame("Surrender")
    if bay.args.capture:
        bay.send("police", "shot SurrenderFront")
        bay.wait("police", "PRYORS_SURRENDER local=0 held=1 lift=1.000 ")
        front = bay.folder / "police.cmd.png"
        for _ in range(80):
            if front.exists():
                time.sleep(.25)
                front.replace(bay.args.capture / "SurrenderFront.png")
                break
            time.sleep(.15)
        else:
            raise TimeoutError("SurrenderFront")
    bay.send("thief","policefire on")
    bay.send("thief","policefire off")
    blocked = step("blocked")
    assert blocked["ammo"] == ready["ammo"] and blocked["surrendered"] == 1, blocked
    bay.send("thief","surrender off")
    peer("thief", surrendered=0, can=1)
    assert step("cancel")["surrendered"] == 0
    hands_up(False)
    if bay.args.capture:
        assert (skin / "skin.bin").stat().st_size and (skin / "skin_topology.txt").is_file(), skin

    first = cuff("first")
    early = step("early")
    # Exclude the ordinary 80 ms interaction debounce from this check.
    assert .08 < early["now"] - (first - 15) < 3, early
    pending(early, first)
    step("helper")
    bay.wait("civil","job=0 .*out=0 ",30)
    bay.send("civil","use on")
    try:
        peer("thief", down=0, custody=0)
    finally:
        bay.send("civil","use off")
    released = step("release")
    assert released["now"] - (first - 15) >= 5, released
    assert all(released[k] == 0 for k in ("until", "down", "out", "officer", "funds", "arrests")), released
    replicated(0)

    second = cuff("second")
    assert second > first
    end = time.monotonic() + 75
    sample = 0
    last_pending = 0
    while time.monotonic() < end:
        sample += 1
        result = step(f"check{sample}", .25)
        if result["now"] < second:
            pending(result, second)
            last_pending = result["now"]
        elif result["arrests"]:
            break
    else:
        raise AssertionError("Automatic arrest did not settle")
    assert 0 < second - last_pending < 1 and 0 <= result["now"] - second < 2, result
    assert result["until"] == result["officer"] == 0 and result["arrests"] == 1 and result["funds"] == 450, result
    replicated(0)
    retry = step("retry")
    assert retry["arrests"] == 1 and retry["funds"] == 450, retry
    log = (bay.folder / "police.log").read_text(encoding="utf-8", errors="replace")
    payments = [line for line in log.splitlines() if "PRYORS_CITY payout=1 " in line]
    assert len(payments) == 1 and "saved=1 " in payments[0] and "value=450 " in payments[0], payments
    # A new life may be arrested again. Use the actual interaction binding to
    # bring the second booking forward, then check both receipts.
    bay.wait("thief", "job=0 .*out=0 ", 60)
    stage("manual")
    bay.send("thief","surrender on")
    peer("thief", surrendered=1)
    assert step("offered")["surrendered"] == 1
    bay.use("police")
    peer("thief", surrendered=0, custody=1)
    bay.send("thief","surrender off")
    third = step("manualstart")["until"]
    assert third > second
    replicated(third)
    for i in range(60):
        state = step(f"hold{i}", .2)
        assert state["arrests"] == 1 and state["until"] == third, state
        if state["now"] >= third - 12:
            break
    else:
        raise AssertionError("Booking delay did not elapse")
    bay.use("police")
    booked = step("manual")
    assert booked["now"] < third and booked["until"] == 0, booked
    assert booked["arrests"] == 2 and booked["funds"] == 900, booked
    replicated(0)
    assert step("remote")["points"] == 2
    step("return")
    bay.use("police")
    ended = step("ended", .6)
    assert ended["kit"] == ended["duty"] == 0 and ended["points"] == 2, ended
    bay.send("police", "tap left")
    pistol = step("checkpistol", .5)
    assert pistol["points"] == 1 and pistol["pistol"] > ended["pistol"], pistol
    bay.send("police", "tap right")
    rifle = step("checkrifle", .5)
    assert rifle["points"] == 0 and rifle["rifle"] > pistol["rifle"], rifle
    bay.send("police", "tap up")
    assert step("checkempty", .5)["points"] == 0
    bay.use("police")
    assert step("again", .6)["kit"] == 1
    bay.use("police")
    assert step("restart", .6)["duty"] == 1
    print("PASS kit, duty, return, exchange, restart, dispatch, surrender, cancellation, blocked fire, release, replicated custody, early refusal, automatic and manual payment")


if __name__ == "__main__":
    bay.folder = Path(tempfile.mkdtemp(prefix="police-custody-", dir=bay.OUTPUT))
    if bay.args.capture:
        bay.args.capture.mkdir(parents=True, exist_ok=True)
    print(bay.folder, flush=True)
    try:
        exercise()
    finally:
        for process in bay.sessions.values():
            if process.poll() is None:
                process.terminate()
                process.wait(30)
