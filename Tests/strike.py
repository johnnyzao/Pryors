"""Breaking the glass of a display with the weapon in the hands, with the game's own code and all 13 weapons.

python Tests/strike.py
Reads Motion/Strike.bin the way PryorsSmash.cpp does, then runs the gesture over the recorded stand and crouch with the
program of Tests/arm_layers.py: both bodies, both shoulders, one blow and two. The part that strikes must meet the glass at
the second it breaks, the arms must keep their length and the pose of the game must be back at the end.
It does not open the game. The free fist has its own test, Tests/smash.py.
"""
import re
import struct
import sys
from pathlib import Path

import numpy as np

import arm_layers
from arm_layers import native

ROOT = native.ROOT
LAST, AGAIN, START = .42, .5, .6
AIMS = {0: 111., 1: 82., 2: 94.}


def clip():
    data = (ROOT / "Content/Pryors/Motion/Strike.bin").read_bytes()
    assert data == (ROOT / "Assets/Characters/Motion/Strike.bin").read_bytes(), "Bake again"
    magic, version, moving, still, total, hz, before = struct.unpack_from("<4s4I2f", data)
    assert (magic, version, total, hz) == (b"STRK", 1, 78, 60.) and abs(before - .6) < 1e-6
    at, names, out = 28, [], {}
    for _ in range(moving + still):
        size = struct.unpack_from("<H", data, at)[0]
        names.append(data[at + 2:at + 2 + size].decode())
        at += 2 + size
    assert names[moving - 1] == "weapon" and "hand_l" in names[:moving] and "hand_r" in names[:moving]
    for _ in range(total):
        weapon, body, aim, frames, *blow = struct.unpack_from("<4I3f", data, at)
        at += 28 + still * 14
        keys = np.frombuffer(data, "<i2", frames * (moving + 1) * 7, at).reshape(frames, moving + 1, 7).astype(float)
        at += keys.size * 2
        held = keys[round(before * hz), moving]
        turn = held[3:] / np.linalg.norm(held[3:])
        # The part that strikes, in the space of the weapon.
        point = native.turned(turn * [-1, -1, -1, 1], np.array(blow) - held[:3] / 100)
        out[weapon, body, aim] = np.array(blow), point
    assert at == len(data) and len(out) == 78
    return out


def main():
    glass = (ROOT / "Source/Pryors/Gameplay/PryorsGlass.h").read_text("utf-8")
    assert re.search(r"Last=\.42,Again=\.5,Twice=1\.45", glass)
    strikes, failures = clip(), []
    for case, (blow, _) in strikes.items():
        if abs(blow[2] - AIMS[case[2]]) > 2.5 or abs(blow[0]) > 3 or not 45 < blow[1] < 86:
            failures.append(f"{case}: recorded blow at {blow.round(1)}")

    head, takes = native.takes(), []
    for take in head["takes"]:
        if take["kind"] != "S" or take["pace"] not in "0c" or any(t["design"] == take["design"] and t["body"] == take["body"] and t["pace"] == take["pace"] for t in takes):
            continue
        for kind in "WT" if take["pace"] == "0" else "W":
            for wait in (1., 1.5):
                frames = round((START + wait + .5) * take["hz"])
                poses, track = np.tile(take["poses"][:1], (frames, 1, 1)), [[i / take["hz"], *take["track"][0][1:]] for i in range(frames)]
                takes.append(take | {"kind": kind, "name": f"strike {kind} {wait}", "events": [["s", START, wait]], "wait": wait, "frames": frames, "poses": poses, "track": track})
    assert len(takes) == 13 * 2 * 3 * 2, len(takes)
    head["takes"] = takes
    found = arm_layers.layers(head=head)
    worst = {"miss": 0, "through": 0, "hands": 0, "turn": 0, "move": 0, "shake": 0, "arm": 0, "back": 0}
    limits = {"miss": 4., "through": 3., "hands": 1., "turn": 45., "move": 34., "shake": 30., "arm": .1, "back": .2}
    for design, (some, rows) in found.items():
        for index, take in enumerate(some):
            for side in (0, 1):
                r = rows[(rows[:, 0] == index) & (rows[:, 1] == side)]
                name, hz, end = arm_layers.named(some, r[0]), take["hz"], START + take["wait"]
                aim = 1 if take["pace"] == "c" else 2 if take["kind"] == "T" else 0
                goal, tip = np.array([0, 62, AIMS[aim]]), strikes[design, take["body"], aim][1] * [1, -1 if side else 1, 1]
                place, turn = r[:, 4:7], r[:, 7:11]
                point = place + native.turned(turn, np.tile(tip, (len(r), 1)))
                hits = [end - LAST] + [end - LAST - AGAIN] * (take["wait"] > 1.4)
                ahead = np.where(point[:, 1] > goal[1] - 7, goal[2] - point[:, 2], 0) if aim == 2 else point[:, 1] - goal[1]
                support = r[:, 18:21] if not side else r[:, 11:14]
                on = [native.turned(turn[round(h * hz)] * [-1, -1, -1, 1], support[round(h * hz)] - place[round(h * hz)]) for h in hits]
                found_here = {
                    "miss": max(np.linalg.norm(point[round(h * hz)] - goal) for h in hits),
                    "through": ahead.max(),
                    "hands": np.linalg.norm(on[0] - on[-1]),
                    "turn": native.angle(turn[1:], turn[:-1]).max(),
                    "move": np.linalg.norm(np.diff(place, axis=0), axis=1).max(),
                    "shake": np.linalg.norm(np.diff(place, 2, axis=0), axis=1).max(),
                    "arm": max(np.ptp(np.linalg.norm(r[:, a:a + 3] - r[:, b:b + 3], axis=1)) for a, b in ((11, 25), (18, 28))),
                    "back": np.linalg.norm(place[-1] - place[round(START * hz) - 1])}
                if not np.isfinite(r).all() or not r[:, 3].all():
                    failures.append(f"{name}: the weapon is gone or a bone went to nowhere")
                for what, value in found_here.items():
                    worst[what] = max(worst[what], value)
                    # The top of the counter always breaks at the first blow, so the weapon may go on a little.
                    if value > (6. if what == "through" and aim == 2 else limits[what]):
                        failures.append(f"{name}: {what} {value:.1f}, at most {limits[what]:g}")
    print("\n".join(failures[:60] + ([f"and {len(failures) - 60} more"] if len(failures) > 60 else [])) or f"PASS strikes: {len(takes)} takes, both shoulders")
    print("worst: " + ", ".join(f"{k} {v:.2f}" for k, v in worst.items()))
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
