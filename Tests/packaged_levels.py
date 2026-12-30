"""Verify Windows IoStore membership and open each playable level in Development."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def verify_container(container, tool, folder, required):
    listing = folder / "container.csv"
    subprocess.run([tool, f"-ListContainer={container}", f"-Csv={listing}",
                    f"-abslog={folder / 'listing.log'}", "-unattended", "-nopak"],
                   check=True, timeout=120, cwd=folder)
    with listing.open(encoding="utf-8-sig") as source:
        present = {row["Filename"].replace("../../../Pryors/Content/", "/Game/")[:-5]
                   for row in csv.DictReader(source, skipinitialspace=True)
                   if row["Filename"].endswith(".umap")}
    if "/Game/Pryors/Maps/Marina" in present or required - present:
        raise RuntimeError(f"Unexpected package maps. Missing {sorted(required - present)}, found {sorted(present)}")


def visit(exe, level, folder):
    log = folder / "game.log"
    folder.mkdir()
    with subprocess.Popen([exe, level, "-NullRHI", "-NoSound", "-NoSteam", "-NoLiveCoding",
                           "-NoPryorsBooking", "-NoAnalytics", "-unattended", "-multiprocess",
                           "-nosplash", "-nop4", "-forcelogflush", "-NoCrashDialog",
                           f"-UserDir={folder / 'user'}", f"-abslog={log}"],
                          cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            until = time.monotonic() + 180
            while time.monotonic() < until:
                text = log.read_text(errors="replace") if log.exists() else ""
                if child.poll() is not None or any(token in text for token in (
                        "Fatal error:", "Assertion failed:", "Failed to enter ", "TravelFailure:")):
                    raise RuntimeError(f"Failed to open {level}, see {log}")
                if "Build Configuration: Development" in text and f"seconds to LoadMap({level})" in text:
                    print(f"Loaded {level}", flush=True)
                    return
                time.sleep(0.5)
            raise TimeoutError(log)
        finally:
            if child.poll() is None:
                child.terminate()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("engine", type=Path)
    args = parser.parse_args()
    exe = args.exe.resolve(strict=True)
    from package_maps import REQUIRED
    maps = subprocess.check_output(["powershell.exe", "-NoProfile", "-File",
                                    ROOT / "Tools/Get-PryorsMaps.ps1", "-Root", ROOT], text=True).strip().split("+")
    if REQUIRED - set(maps):
        raise RuntimeError(f"Missing required maps: {sorted(REQUIRED - set(maps))}")
    (ROOT / "output").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="packaged-levels-", dir=ROOT / "output"))
    print(folder, flush=True)
    evidence = os.environ.get("PRYORS_RELEASE_EVIDENCE")
    if evidence:
        sys.path.insert(0, str(ROOT / "Tools/Installer"))
        from candidate import package_files
        receipt = {"configuration": "Development", "maps": maps, "loaded": [],
                   "package": package_files(exe.parents[3])}
    verify_container(exe.parents[2] / "Content/Paks/Pryors-Windows.utoc",
                     args.engine / "Engine/Binaries/Win64/UnrealPak.exe", folder, set(maps))
    for level in maps:
        if level != "/Game/Pryors/Maps/MenuBasement":  # Streamed dependency, not a travel destination.
            visit(exe, level, folder / Path(level).name)
            if evidence:
                receipt["loaded"].append(level)
    if evidence:
        with (Path(evidence) / "levels.json").open("x", encoding="utf-8") as target:
            json.dump(receipt, target)


if __name__ == "__main__":
    main()
