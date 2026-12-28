"""Run the existing PRYORS Natural probe via RunTest, or check a saved run offline."""
import argparse
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]


def check(folder, expected=None):
    log = (folder / "test.log").read_text(encoding="utf-8", errors="replace")
    command = next((line for line in log.splitlines() if "LogInit: Command Line:" in line), "")
    rate = re.search(r"-FPS=(\d+)\b", command)
    if not rate or not all(flag in command for flag in (
        "/Maps/TestZone", "-NaturalImpactTest", "-UseFixedTimeStep", "-RenderOffscreen",
        "-ExecCmds=Pryors.TestNaturalImpacts",
    )):
        raise ValueError(f"{folder}: missing fixed-step Natural TestZone command")
    fps = int(rate[1])
    if expected is not None and fps != expected:
        raise ValueError(f"{folder}: expected {expected} Hz, found {fps}")
    records = re.findall(r"NATURAL_PROBE ([^\r\n]+)", log)
    first = re.fullmatch(r"profiles=10 rendered=1 pieces=([1-9]\d*)", records[0]) if records else None
    if not first or records[1:] != ["clean=1"]:
        raise ValueError(f"{folder}: incomplete or failed probe {records}")
    if any(token in log for token in ("Fatal error:", "Assertion failed", "Ensure condition failed")):
        raise ValueError(f"{folder}: inspect the engine failure in test.log")
    with (folder / "natural.png").open("rb") as image:
        if image.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"{folder}: invalid PNG signature")
        image.seek(-12, 2)
        if image.read(12) != b"\x00\x00\x00\x00IEND\xaeB\x60\x82":
            raise ValueError(f"{folder}: incomplete PNG")
    print(f"PASS {fps} Hz, 10 profiles, {first[1]} pieces at sample, clean. Inspect {folder / 'natural.png'}")
    return fps


def run(fps, engine):
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise ValueError("Launch run through python Tools/RunTest.py -n 1 -- <script> run <fps>")
    sys.path.insert(0, str(ROOT / "Tests"))
    from pryors_editor import run_game

    editor = engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    if not editor.is_file():
        raise FileNotFoundError(f"Set UE_ROOT or pass --engine. Missing {editor}")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    folder = ROOT / "output" / "natural-unreal" / str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder, flush=True)
    args = [
        str(editor), str(ROOT / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit",
        "-game", "-NoSound", "-RenderOffscreen", "-unattended", "-nop4", "-NoLiveCoding", "-NoAnalytics",
        "-nosplash", "-NoSteam", "-NoCrashDialog", "-UseFixedTimeStep", f"-FPS={fps}",
        f"-ModelContextProtocolPort={port}", "-ResX=1152", "-ResY=720", "-windowed",
        "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", "-NaturalImpactTest",
        "-ExecCmds=Pryors.TestNaturalImpacts", f"-NaturalCapture={folder / 'natural.png'}",
        f"-abslog={folder / 'test.log'}", f"-UserDir={folder / 'profile'}",
    ]
    with (folder / "console.txt").open("w") as stream:
        run_game(args, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=300, check=True)
    check(folder, fps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    launch = modes.add_parser("run")
    launch.add_argument("fps", type=int, choices=(4, 60))
    launch.add_argument("--engine", type=Path, default=Path(os.getenv("UE_ROOT") or "E:/EpicGames/UE_5.9"))
    offline = modes.add_parser("check")
    offline.add_argument("folders", type=Path, nargs="+")
    offline.add_argument("--pair", action="store_true", help="Require both the 4 and 60 Hz samples")
    args = parser.parse_args()
    try:
        if args.mode == "run":
            run(args.fps, args.engine)
        else:
            rates = {check(path) for path in args.folders}
            if args.pair and not {4, 60}.issubset(rates):
                raise ValueError("Both 4 and 60 Hz runs are required")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"FAIL {error}\n")


if __name__ == "__main__":
    main()
