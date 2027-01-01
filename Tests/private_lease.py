"""Exercise the rental board with the actual interaction key, travel and an isolated vault.

python -B Tools/RunTest.py -n 1 -- Tests/private_lease.py
"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from pryors_editor import ROOT, launch_game

EDITOR = Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9")) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
HOME = "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode"


def check(out, number, cash, portuguese, options=()):
    user = out / "user"
    log = out / "run.log"
    save = user / "Saved/SaveGames/Base-v1.txt"
    save.parent.mkdir(parents=True)
    seed = f"{cash},3,0,2"
    save.write_text(seed, encoding="ascii")
    job = launch_game([str(EDITOR), str(ROOT / "Pryors.uproject"), HOME, "-game", "-unattended", "-NoSound",
                       "-RenderOffscreen", "-windowed", "-ResX=1600", "-ResY=900", "-NoLiveCoding", "-NoAnalytics",
                       "-NoSteam", "-NoSplash", "-NoCrashDialog", "-nop4", "-multiprocess", "-NoSaveConfig",
                       "-NoAssetRegistryCacheWrite", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
                       "-HomeKitTest", *options, f"-LeaseTest={number}", "-PryorsLanguage=pt-PT" if portuguese else "-PryorsLanguage=en",
                       f"-HomeKitShots={out}/", f"-UserDir={user}", f"-abslog={log}"],
                      cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.wait(timeout=360)
    except subprocess.TimeoutExpired:
        job.kill()
        job.wait()
        raise
    text = log.read_text(encoding="utf-8", errors="replace")
    print("\n".join(line for line in text.splitlines() if "HOME_KIT " in line or "PRIVATE_LEASE " in line), flush=True)
    assert text.count("HOME_KIT RESULT PASS") == 1
    for step in ("terms open without charging", "cancel leaves cash and land untouched",
                 "holding use cannot confirm", "release leaves the terms open"):
        assert f"HOME_KIT ok {step}" in text, step
    assert not any(word in text for word in ("HOME_KIT FAIL", "Fatal error", "Ensure condition failed", "Accessed None"))
    for capture in ("arrival.png", "sign.png", "terms.png"):
        assert (out / capture).is_file(), capture
    data = save.read_text(encoding="utf-8-sig")
    if cash < 120000:
        assert data == seed and "PRIVATE_LEASE saved" not in text
    else:
        fields = data.split(",")
        assert text.count("PRIVATE_LEASE saved") == 1
        assert fields[:4] == ["30000", "3", "0", "2"] and fields[11] == "1" and fields[19] == str(number)
        assert (out / "leased.png").is_file()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "short", "all"], default="all")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="lease-test-", dir=ROOT / "output"))
    print(folder, flush=True)
    failures = []
    names = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh")
    cases = [(name, plot, 150000, plot == 5) for plot, name in enumerate(names, 1)]
    for name, plot, cash, pt in cases + [("short", 1, 119999, False)]:
        if args.case in ("all", name):
            try:
                check(folder / name, plot, cash, pt, ["-LeaseWalk"])
            except AssertionError as error:
                failures.append(name)
                print(f"FAIL {name} {error} (see {folder / name / 'run.log'})", flush=True)
    if failures:
        raise SystemExit("Failed private lease cases: " + ", ".join(failures))
    print("PASS private lease")
