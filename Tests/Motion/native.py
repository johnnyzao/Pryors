"""Compiles the probes of this folder and reads the recorded takes. Nothing here opens the game."""
import json
import lzma
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIXTURES = HERE.parent / "Fixtures/Motion"
NAMES = ("MK4-A", "PX9-S", "R-880", "AWX", "KA-47", "MX7", "GR-12", "VX-9", "Desert Hawk", "R-38", "T-45", "LB-6", "G-200")
BODY = ("Raven", "Hush")
sys.path[:0] = [str(HERE), str(HERE.parent)]


def build(source, folder, headers):
    """Writes the cut pieces beside the program and compiles it there."""
    from loot_reveal import compiler
    folder = Path(folder).resolve()
    for name, text in headers.items():
        (folder / name).write_text(text, "utf-8-sig")
    content = (ROOT / "Content").as_posix()
    (folder / "Content.h").write_text(f'#define PRYORS_CONTENT "{content}"\n', "utf-8")
    exe = folder / (Path(source).stem + ".exe")
    run = subprocess.run(compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /O2 /EHsc /D_CRT_SECURE_NO_WARNINGS /FIarray /FI"{folder / "Content.h"}" '
                         f'/I"{folder}" /I"{HERE}" "{HERE / source}" /Fo"{folder}\\\\" /Fe"{exe}"', shell=True, capture_output=True, cwd=folder)
    if run.returncode:
        text = (run.stdout + run.stderr).decode("utf-8", "replace")
        errors = [line for line in text.splitlines() if "error" in line] or [text[-800:]]
        raise SystemExit(f"{source} does not compile with the game's code:\n" + "\n".join(errors[:12]))
    return exe


def times(a, b):
    x, y, z, w = np.moveaxis(a, -1, 0)
    i, j, k, r = np.moveaxis(b, -1, 0)
    return np.stack([w * i + x * r + y * k - z * j, w * j - x * k + y * r + z * i, w * k + x * j - y * i + z * r, w * r - x * i - y * j - z * k], -1)


def turned(q, v):
    return v + 2 * np.cross(q[..., :3], np.cross(q[..., :3], v) + q[..., 3:] * v)


def takes():
    """Head and takes of Strides.xz. Each take gets its poses in component space, frames x bones x 7."""
    raw = lzma.decompress((FIXTURES / "Strides.xz").read_bytes())
    size = struct.unpack_from("<i", raw)[0]
    head, at = json.loads(raw[4:4 + size]), 4 + size
    parents, count, all_rows = head["parents"], len(head["bones"]), []
    for take in head["takes"]:
        frames = take["frames"]
        rows = np.frombuffer(raw, "<i2", count * 7 * frames, at).reshape(-1, frames)
        at += 2 * count * 7 * frames
        all_rows.append(np.cumsum(rows, 1, dtype=np.int64).T)
    # Every frame of every take goes down the skeleton together.
    rows = np.concatenate(all_rows).reshape(-1, count, 7).astype(float)
    place, turn = rows[..., :3] / 50, rows[..., 3:] / 16000
    turn /= np.linalg.norm(turn, axis=-1, keepdims=True)
    for bone, parent in enumerate(parents):
        if parent >= 0:
            place[:, bone] = place[:, parent] + turned(turn[:, parent], place[:, bone])
            turn[:, bone] = times(turn[:, parent], turn[:, bone])
    ends = np.cumsum([take["frames"] for take in head["takes"]])[:-1]
    for take, poses in zip(head["takes"], np.split(np.concatenate([place, turn], -1), ends)):
        take["poses"] = poses
    assert at == len(raw)
    return head


def feed(head, some, path):
    """The takes of one weapon as ArmLayers.cpp reads them."""
    def text(value):
        value = value.encode()
        return struct.pack("<i", len(value)) + value

    out = [struct.pack("<i", len(head["bones"]))]
    out += [text(b) + struct.pack("<i", p) for b, p in zip(head["bones"], head["parents"])]
    out += [np.array(head["refs"], "<f4").tobytes(), np.array(head["grips"][str(some[0]["design"])], "<f4").tobytes(),
            np.array(head["partners"], "<i4").tobytes(), struct.pack("<i", len(some))]
    for take in some:
        out += [text(take["name"]), text(take["kind"]), text(take["pace"]), struct.pack("<4i", take["hz"], take["body"], take["design"], len(take["events"]))]
        out += [text(e[0]) + struct.pack("<2f", *e[1:]) for e in take["events"]]
        out.append(struct.pack("<i", take["frames"]))
        poses = take["poses"].reshape(take["frames"], -1)
        out.append(np.concatenate([np.array(take["track"]), poses], 1).astype("<f4").tobytes())
    Path(path).write_bytes(b"".join(out))


def angle(a, b):
    return np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
