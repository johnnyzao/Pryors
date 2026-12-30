"""Offline release checks. No engine process, installer launch or publication."""
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools/Installer"))
from candidate import GAME, PAKS, STREAMED, package_files, seal, sha, sources, stage
from package_maps import REQUIRED


def refused(check, message):
    try:
        check()
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError(f"Expected refusal for {message}")


def run():
    (ROOT / "output").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="candidate-") as work:
        folder = Path(work)
        windows = folder / "Windows"
        exe = windows / GAME
        runtime = exe.with_name("runtime.dll")
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"development")
        runtime.write_bytes(b"runtime")
        container = windows / PAKS / "Pryors-Windows.utoc"
        container.parent.mkdir(parents=True)
        container.write_bytes(b"index")
        container.with_suffix(".ucas").write_bytes(b"levels")
        setup = folder / "PRYORS-Setup.exe"
        setup.write_bytes(b"installer")
        previous = folder / "previous"
        previous.write_bytes(b"working installation")
        version = "0.0.1"
        archive = folder / f"PRYORS-{version}.zip"
        maps = sorted(REQUIRED)
        receipt = {"maps": maps, "loaded": sorted(REQUIRED - {STREAMED}), "configuration": "Development",
                   "package": package_files(windows)}
        inputs = sources(ROOT)
        assert {"Services/Guilds/src/progress.sql", "Services/Guilds/src/schema.sql",
                "Services/Guilds/package.json", "Tools/Installer/Game.cs"} <= inputs.keys()

        def prepare(**override):
            return stage(windows, version, "a" * 40, {**receipt, **override}, maps, inputs)

        candidate = prepare()
        tested = sha(exe)

        def pack(changed=None):
            with zipfile.ZipFile(archive, "w") as target:
                for path in (exe, runtime, container, container.with_suffix(".ucas")):
                    name = "PRYORS/" + path.relative_to(windows).as_posix()
                    target.writestr(name, b"changed" if changed == path else path.read_bytes())

        pack()
        result = seal(candidate, folder, tested, inputs)
        assert result["installer"]["sha256"] == sha(setup) and result["publisherProvenance"] == "not verified"
        assert result["archive"]["sha256"] == sha(archive) and result["archive"]["version"] == version
        refused(lambda: prepare(configuration="DebugGame"), "Map test evidence")
        refused(lambda: prepare(loaded=[]), "Map test evidence")
        refused(lambda: prepare(maps=maps[:-1]), "Map test evidence")
        refused(lambda: seal(candidate, folder, "0" * 64, inputs), "Candidate changed")
        refused(lambda: seal(candidate, folder, tested, {}), "Candidate changed")
        for changed in (exe, runtime, container, container.with_suffix(".ucas")):
            pack(changed)
            refused(lambda: seal(candidate, folder, tested, inputs), "Archive differs")
        assert previous.read_bytes() == b"working installation"
        print("PASS candidate, configuration, map loads, revision inputs, binary, runtime and IoStore parity")


if __name__ == "__main__":
    run()
