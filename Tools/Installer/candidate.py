"""Bind local Development test evidence to one release archive. No publishing or signing."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
GAME = "Pryors/Binaries/Win64/Pryors.exe"
PAKS = "Pryors/Content/Paks/"
STREAMED = "/Game/Pryors/Maps/MenuBasement"


def digest(stream):
    state = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        state.update(chunk)
    return state.hexdigest()


def sha(path):
    with path.open("rb") as stream:
        return digest(stream)


def sources(root):
    paths = [root / "Services/Guilds/package.json", root / "Services/Guilds/src/schema.sql",
             root / "Services/Guilds/src/progress.sql", root / "Pryors.uproject",
             root / "Config/DefaultGame.ini", root / "Tools/Get-PryorsMaps.ps1",
             root / "Tests/packaged_levels.py", root / "Tests/AlphaNet.ps1"]
    for folder, patterns in (("Services/Guilds/src", ("*.js",)),
                             ("Tools/Installer", ("*.cs", "*.manifest", "*.ps1", "candidate.py"))):
        for pattern in patterns:
            paths.extend(sorted((root / folder).glob(pattern)))
    return {path.relative_to(root).as_posix(): sha(path) for path in paths}


def package_files(windows):
    containers = sorted(path for path in (windows / PAKS).iterdir() if path.suffix.lower() in {".utoc", ".ucas", ".pak"})
    if not any(path.name == "Pryors-Windows.utoc" for path in containers) or not any(
            path.suffix.lower() == ".ucas" for path in containers):
        raise ValueError("Missing game container")
    return {path.relative_to(windows).as_posix(): sha(path) for path in [windows / GAME, *containers]}


def dependencies(windows):
    files = sorted((windows / GAME).parent.glob("*.dll"))
    if not files:
        raise ValueError("Missing runtime DLLs")
    return {path.relative_to(windows).as_posix(): sha(path) for path in files}


def stage(windows, version, revision, receipt, maps, inputs):
    if not re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}", version) or not re.fullmatch("(?:[0-9a-f]{40}|[0-9a-f]{64})", revision):
        raise ValueError("Invalid candidate identity")
    if (receipt["configuration"] != "Development" or len(set(maps)) != len(maps) or STREAMED not in maps
            or sorted(maps) != sorted(receipt["maps"])
            or sorted(receipt["loaded"]) != sorted(level for level in maps if level != STREAMED)
            or receipt["package"] != package_files(windows)):
        raise ValueError("Map test evidence does not match this package")
    return {"schema": 1, "version": version, "revision": revision, "levels": receipt,
            "dependencies": dependencies(windows), "inputs": inputs}


def seal(candidate, folder, tested_hash, inputs):
    # The caller runs AlphaNet with this exact executable hash and the expected version.
    version = candidate["version"]
    if candidate["inputs"] != inputs or candidate["levels"]["package"][GAME] != tested_hash.lower():
        raise ValueError("Candidate changed between tests")
    archive = folder / f"PRYORS-{version}.zip"
    if archive.stat().st_size >= 2**31:
        raise ValueError("GitHub release assets must be smaller than 2 GiB. Repackage before publishing.")
    setup = folder / "PRYORS-Setup.exe"
    expected = {**candidate["levels"]["package"], **candidate["dependencies"]}
    with zipfile.ZipFile(archive) as package:
        names = [entry.filename.casefold() for entry in package.infolist()]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate archive entry")
        for entry in package.infolist():
            path = entry.filename.removeprefix("PRYORS/")
            if ((path.startswith(PAKS) and path.lower().endswith((".pak", ".ucas", ".utoc")))
                    or (Path(path).parent == Path(GAME).parent and path.lower().endswith(".dll"))):
                if path not in expected:
                    raise ValueError("Unrecorded package dependency")
        for path, target in expected.items():
            with package.open("PRYORS/" + path) as stream:
                if digest(stream) != target:
                    raise ValueError(f"Archive differs from tested file {path}")
        unpacked = sum(entry.file_size for entry in package.infolist())
    feed = {"version": version, "file": archive.name, "sha256": sha(archive),
            "size": archive.stat().st_size, "unpacked": unpacked}
    return {**candidate, "archive": feed, "installer": {"file": setup.name, "sha256": sha(setup)},
            "publisherProvenance": "not verified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("stage", "seal"))
    parser.add_argument("work", type=Path)
    parser.add_argument("--version")
    parser.add_argument("--tested-hash")
    args = parser.parse_args()
    staged = args.work / "staged.json"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if args.step == "stage":
        receipt = json.loads((args.work / "levels.json").read_text(encoding="utf-8"))
        maps = subprocess.check_output(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                        ROOT / "Tools/Get-PryorsMaps.ps1", "-Root", ROOT], text=True).strip().split("+")
        candidate = stage(ROOT / "Builds/Pryors/Windows", args.version, revision, receipt, maps, sources(ROOT))
        staged.write_text(json.dumps(candidate, indent=2), encoding="utf-8")
    else:
        candidate = json.loads(staged.read_text(encoding="utf-8"))
        if revision != candidate["revision"]:
            raise ValueError("Source revision changed during candidate checks")
        folder = ROOT / "Builds/Release" / candidate["version"]
        result = seal(candidate, folder, args.tested_hash, sources(ROOT))
        (folder / "candidate.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        (folder / "latest.json").write_text(json.dumps(result["archive"]), encoding="utf-8")


if __name__ == "__main__":
    main()
