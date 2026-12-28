"""Development TestZone K trials. Run through Tools/RunTest.py with one editor."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import tempfile

from field_inventory import TESTZONE, Probe, engine_editor, launch_game
from pryors_output import OUTPUT

ROOT = OUTPUT.parent

# Exercise the large box while there is still space in the fresh TestZone pack.
CASES = ((12, "G-200", 200), (9, "R-38", 6), (10, "T-45", 50), (11, "LB-6", 60))


def require(ok, message, state):
    if not ok:
        raise AssertionError((message, state))


def advance(probe, state, ms):
    target = state["world_ms"] + ms
    return probe.until(lambda s: s["world_ms"] >= target, f"wait {ms} ms of world time", 10)


def equip(probe, design, size):
    probe.tap("K")
    initial = probe.run(f"weaponTrial {design} equip")
    advance(probe, initial, 900)
    state = probe.run(f"weaponTrial {design} check")
    require((state["design"], state["capacity"], state["ammo"]) == (design, size, size)
            and state["reserve"] >= size, "equipped magazine and spare", state)
    return state


def exercise(probe, full_box=False):
    probe.run("state", timeout=180)
    probe.until(lambda s: s["ready"] and s["view"] == 0, "inventory ready", 30)
    probe.run("road")
    for design, name, size in CASES:
        initial = equip(probe, design, size)
        try:
            down = probe.key("left", True)
            held = advance(probe, down, 650)
        finally:
            released = probe.key("left", False)
        stopped = advance(probe, released, 400)
        fired = size - stopped["ammo"]
        require(held["ammo"] == size - 1 if design == 9 else held["ammo"] <= size - 2,
                f"{name} held trigger", held)
        require(0 < fired < size and (design != 9 or fired == 1) and stopped["ammo"] == released["ammo"]
                and stopped["reserve"] == initial["reserve"], f"{name} release", stopped)
        started = probe.tap("R")
        require(started["reloading"], f"{name} manual reload", started)
        done = probe.until(lambda s: not s["reloading"], f"{name} reload ended", 12)
        advance(probe, done, 200)
        after = probe.run(f"weaponTrial {design} check")
        require((after["ammo"], after["reserve"]) == (size, initial["reserve"] - fired),
                f"{name} reload accounting", after)
        print(f"PASS {name} via K, {fired} shots, {size} loaded, {after['reserve']} spare", flush=True)

        if design == 12 and full_box:
            # K replenishes the trial. A complete automatic cycle crosses 127 and the 120-round stack limit.
            fresh = equip(probe, design, size)
            try:
                probe.key("left", True)
                # One wait for both: the probe answers every 0.25 s and the reload is short.
                empty = probe.until(lambda s: s["ammo"] == 0 and s["reloading"], "200 shots and automatic reload", 120)
            finally:
                probe.key("left", False)
            require(empty["reserve"] == fresh["reserve"], "reserve untouched until reload", empty)
            done = probe.until(lambda s: not s["reloading"], "automatic reload ended", 12)
            advance(probe, done, 200)
            after = probe.run(f"weaponTrial {design} check")
            require((after["ammo"], after["reserve"]) == (200, fresh["reserve"] - 200),
                    "200-round reload across rifle stacks", after)
            print("PASS G-200 full box, automatic reload and 200 reserve rounds spent", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-box", action="store_true", help="Also fire all 200 G-200 rounds and check automatic reload")
    parser.add_argument("--editor", type=Path)
    args = parser.parse_args()
    if not os.environ.get("PRYORS_IN_QUEUE"):
        parser.error("Use python Tools/RunTest.py -n 1 -- Tests/weapon_trials.py [--full-box]")
    editor = (args.editor or engine_editor()).resolve(strict=True)
    out = OUTPUT / "weapon-field-trials"
    out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    print(folder / "field.log", flush=True)
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    process = launch_game([
        str(editor), str(ROOT / "Pryors.uproject"), TESTZONE, "-game", "-RenderOffscreen",
        "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
        "-ini:Engine:[SystemSettings]:r.ScreenPercentage=40", "-ini:Engine:[SystemSettings]:r.ShadowQuality=0",
        "-NoSound", "-nosplash", "-nop4", "-NoLiveCoding", "-unattended", "-NoSteam",
        "-multiprocess", "-NoAssetRegistryCacheWrite", "-NoSaveConfig", "-NoAnalytics",
        "-NoCrashDialog", "-NoLogTimes", "-forcelogflush", "-windowed", "-ResX=1152", "-ResY=720",
        "-ExecCmds=t.MaxFPS 35", f"-ModelContextProtocolPort={port}", f"-UserDir={folder / 'user'}",
        f"-abslog={folder / 'field.log'}", f"-PryorsBayProbe={folder / 'field.cmd'}", "-PryorsFieldTest",
    ], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    probe = Probe(process, folder)
    try:
        exercise(probe, args.full_box)
    except Exception:
        print("\n".join(line for line in probe.tail().splitlines() if
                        any(tag in line for tag in ("WEAPON_TRIAL ", "Error:", "Fatal"))), flush=True)
        raise
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(5)


if __name__ == "__main__":
    main()
