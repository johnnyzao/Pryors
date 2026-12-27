"""Rebuild the approved aircraft from the archive and check one Development instance at a time."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

SCRIPTS = Path(__file__).resolve().parent
ROOT = next(p for p in SCRIPTS.parents if (p / "Pryors.uproject").is_file())
FAMILY = ROOT / "Assets/Vehicles/Helicopter"
SOURCE = FAMILY / "Helicopter.blend"
WORK = ROOT / "output/flight-import"
ENGINE = Path(os.environ.get("UE_ROOT") or "E:/EpicGames/UE_5.9")
BULK = [sys.executable, "-B", str(ROOT / "Tools/Bulk.py")]


def command(args, folder, name, timeout):
    with (folder / name).open("wb") as stream:
        return subprocess.run(
            args, cwd=ROOT, timeout=timeout, stdout=stream, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ).returncode


def prepare(folder):
    expected = next(row.split()[0].lower() for row in (FAMILY / "SHA256SUMS").read_text(
        encoding="utf-8-sig").splitlines() if row.split()[-1] == SOURCE.name)
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if digest != expected:
        raise RuntimeError("The archived source does not match SHA256SUMS.")
    blender = [os.getenv("BLENDER") or "blender", "--background", "--factory-startup", "--disable-autoexec"]
    for script, inputs in (("export_aircraft", [str(SOURCE)]), ("roundtrip", [])):
        args = blender + inputs + ["--python-exit-code", "1", "--python", str(SCRIPTS / (script + ".py"))]
        if command(args, folder, script + ".log", 180):
            raise RuntimeError(f"Blender {script} failed. See {folder}")
    manifest = json.loads((folder / "manifest.json").read_text())
    verified = json.loads((folder / "fbx_verified.json").read_text())
    assert manifest["source_sha256"] == digest
    assert set(verified) == {"SM_Body", "SM_MainRotor", "SM_TailRotor"}
    assert sum(v["triangles"] for v in verified.values()) <= 75000
    assert abs(manifest["parts"]["SM_Body"]["minimum"][2]) < .02
    print("FBX verified", verified, flush=True)


def import_and_test(folder, mode):
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         str(ROOT / "Tools/Wait-PryorsModule.ps1")],
        cwd=ROOT, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if mode == "install":
        # Queue waits can outlast the previous Bulk registration. Register on entry.
        subprocess.run(BULK + ["edit", "Import helicopter static meshes, materials and levels"],
                       cwd=ROOT, check=True)
    os.environ["PRYORS_FLIGHT_IMPORT_MODE"] = mode
    log = folder / "editor.log"
    args = [
        str(ENGINE / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
        str(ROOT / "Pryors.uproject"), "-RenderOffscreen", "-unattended", "-nosplash", "-nop4",
        "-NoSound", "-NoMCP", "-multiprocess", "-NoSaveConfig", "-NoLiveCoding", "-NoAnalytics",
        "-NoSourceControl", "-NoAssetRegistryCacheWrite",
        "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", f"-abslog={log}",
        "-ini:Editor:[AudioImporter]:EnableUEWavComp=False",
        f"-ExecutePythonScript={SCRIPTS / 'import_aircraft.py'}",
    ]
    code = command(args, folder, "console.log", 420)
    text = log.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if any(s in line for s in ("FLIGHT_", "LogPython: Error", "Failed to compile Material",
                                    "Default Material will be used", "missing usage flag")):
            print(line, flush=True)
    expected = "FLIGHT_IMPORT_OK" if mode == "install" else "FLIGHT_DRY_OK"
    if code or expected not in text:
        raise RuntimeError(f"Editor failed ({code}). See {log}")
    if mode == "install":
        # The editor process has fully exited. Keep the queue turn at one instance.
        test = [sys.executable, "-B", str(ROOT / "Tools/RunTest.py"),
                "-n", "1", "--", "Tests/flight.py"]
        source = ROOT / "Source/Pryors/Tests/PryorsFlightTest.cpp"
        binary = ROOT / "Binaries/Win64"
        module = json.loads((binary / "UnrealEditor.modules").read_text(
            encoding="utf-8-sig"))["Modules"]["Pryors"]
        if source.stat().st_mtime_ns <= (binary / module).stat().st_mtime_ns:
            test.append("--render")
        print("Flight test", test[-1], "on", module, flush=True)
        subprocess.run(test, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "dry", "install"))
    args = parser.parse_args()
    if args.mode != "prepare" and not os.getenv("PRYORS_IN_QUEUE"):
        parser.error("Use Tools/RunTest.py -n 1 for Unreal.")
    folder = WORK / f"{args.mode}-{time.time_ns()}"
    folder.mkdir(parents=True)
    print(folder, flush=True)
    os.environ["PRYORS_FLIGHT_OUTPUT"] = str(folder)
    prepare(folder)
    if args.mode != "prepare":
        import_and_test(folder, args.mode)


if __name__ == "__main__":
    main()

