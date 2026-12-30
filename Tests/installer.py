"""Installs, updates and removes a small fake game with the real installer.

Uses a local server and folders under output/. The first part runs with --no-register. The part about the old
name runs with --sandbox: its own desktop, Start menu, programs folder and registry key (Software\\PRYORS-Test).
The real shortcuts, registry and installed copy of the game are never touched.
Run: python -B Tests/installer.py
"""
import hashlib
import http.server
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
import uuid
import winreg
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "output" / f"installer-test-{uuid.uuid4().hex}"
HOME = WORK / "Jogo de Teste ção"
FILES, ASKED = {}, []
CUT = 0  # Bytes to send before dropping the connection.


class Feed(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global CUT
        name, wanted = self.path.strip("/"), self.headers.get("Range")
        ASKED.append((name, wanted))
        if name not in FILES:
            return self.send_error(404)
        data, start = FILES[name], 0
        if wanted:
            start = int(wanted.split("=")[1].split("-")[0])
        self.send_response(206 if wanted else 200)
        if wanted:
            self.send_header("Content-Range", f"bytes {start}-{len(data) - 1}/{len(data)}")
        self.send_header("Content-Length", str(len(data) - start))
        self.end_headers()
        body = data[start:]
        if CUT and name.endswith(".zip"):
            body, CUT = body[:CUT], 0
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def publish(version, entries=None, **changes):
    stream = io.BytesIO()
    entries = entries or {"PRYORS/Pryors/Binaries/Win64/Pryors.exe": version.encode(), "PRYORS/Pryors/Content/a.bin": b"a" * 900000,
                          f"PRYORS/only-{version}.txt": b"x"}
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    data, name = stream.getvalue(), f"PRYORS-{version}.zip"
    FILES[name] = data
    feed = dict(version=version, file=name, sha256=hashlib.sha256(data).hexdigest(), size=len(data), unpacked=2000000)
    FILES["latest.json"] = json.dumps({**feed, **changes}).encode()


def run(*options, exe=None):
    command = [str(exe or SETUP), "--silent", "--no-register", "--source", SOURCE]
    command += [] if exe else ["--dir", str(HOME)]
    return subprocess.run(command + list(options), timeout=60).returncode


def installed():
    return (HOME / "version.txt").read_text().strip(), (HOME / "game/Pryors/Binaries/Win64/Pryors.exe").read_text()


def check(name, good):
    print(("PASS " if good else "FAIL ") + name)
    if not good:
        raise SystemExit((HOME / "setup.log").read_text(encoding="utf8") if (HOME / "setup.log").exists() else 1)


def wait_for_removal(path):
    # The running launcher schedules its own removal after exit.
    deadline = time.monotonic() + 60
    while path.exists() and time.monotonic() < deadline:
        time.sleep(.25)


BOX = WORK / f"box-{uuid.uuid4().hex[:8]}"
KEY = rf"Software\PRYORS-Test\{BOX.name}"
PROGRAMS, DESKTOP, START = BOX / "Local/Programs", BOX / "Desktop", BOX / "Start"
# The name before December 2026, kept as codes.
WAS = bytes((83, 104, 97, 100, 121, 112, 111, 114, 116)).decode()
NEW, OLD = PROGRAMS / "PRYORS", PROGRAMS / WAS
OLD_EXE = f"game/{WAS}/Binaries/Win64/{WAS}.exe"
OLD_SAVED = f"game/{WAS}/Saved"
OLD_LAUNCHER = f"{WAS} Launcher.exe"
OLD_LINK = f"{WAS}.lnk"


def shell(script):
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$s=New-Object -ComObject WScript.Shell;" + script],
                         capture_output=True, check=True).stdout.decode("utf8")
    return out.strip().splitlines()


def link(path, target, options=""):
    shell(f"$l=$s.CreateShortcut('{path}');$l.TargetPath='{target}';$l.Arguments='{options}';$l.IconLocation='{target},0';$l.Save()")


def links():
    """name -> target, options and icon of every shortcut on the fake desktop and Start menu."""
    lines = shell(f"Get-ChildItem '{DESKTOP}','{START}' -Filter *.lnk | ForEach-Object {{ $l=$s.CreateShortcut($_.FullName); "
                  "$_.Directory.Name+'/'+$_.Name+'|'+$l.TargetPath+'|'+$l.Arguments+'|'+$l.IconLocation }")
    return {a: b for a, *b in (line.split("|") for line in lines)}


def key(name, value=None):
    try:
        if value:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\{name}") as k:
                winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, str(value))
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\{name}") as k:
            return winreg.QueryValueEx(k, "InstallLocation")[0]
    except FileNotFoundError:
        return None


def box(*options, exe=None):
    return subprocess.run([str(exe or SETUP), "--silent", "--sandbox", str(BOX), "--source", SOURCE, *options], timeout=60).returncode


def old_copy(folder=OLD, register=True):
    """A copy with the old name, as version 0.7.3 leaves it."""
    shutil.rmtree(BOX, ignore_errors=True)
    for name in (WAS, "PRYORS"):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\{name}")
        except FileNotFoundError:
            pass
    for name, text in {OLD_EXE: "0.7.3", OLD_LAUNCHER: "old", "version.txt": "0.7.3", "setup.log": "log",
                       OLD_SAVED + "/progress.sav": "level 9", OLD_SAVED + f"/{WAS}/Guild.json": "guild",
                       OLD_SAVED + "/Config/Windows/GameUserSettings.ini": "settings"}.items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
    DESKTOP.mkdir(parents=True)
    START.mkdir()
    if register:
        key(WAS, folder)


def opened(root):
    log = root / "game/Pryors/Saved/Logs/Pryors.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("LogInit: Display: Engine is initialized. Leaving FEngineLoop::Init()\n")


def retry_migration():
    # A failed download leaves the existing copy usable with its original shortcut.
    old_copy()
    link(DESKTOP / OLD_LINK, OLD / OLD_LAUNCHER)
    publish("0.8.2", sha256="0" * 64)
    check("failed download: the old copy is untouched", box() == 2 and (OLD / OLD_EXE).read_text() == "0.7.3"
          and list(links()) == ["Desktop/" + OLD_LINK] and key(WAS) == str(OLD))
    publish("0.8.2")
    ASKED.clear()
    status = box()
    saved = NEW / "game/Pryors/Saved/progress.sav"
    if status or not saved.exists():
        print(f"Retry exit={status} requests={len(ASKED)} installed={(NEW / 'version.txt').exists()} saved={saved.exists()}")
    check("failed download: trying again works", status == 0 and saved.read_text() == "level 9")


def migration():
    publish("0.8.0")
    old_copy()
    link(DESKTOP / OLD_LINK, OLD / OLD_LAUNCHER)
    link(DESKTOP / "4x3 esticado.lnk", OLD / OLD_EXE, "-fullscreen -ResX=1280 -ResY=960")
    link(DESKTOP / "outro.lnk", pathlib.Path(os.environ["WINDIR"]) / "notepad.exe")
    other = links()["Desktop/outro.lnk"]
    saved = NEW / "game/Pryors/Saved"
    check("old name: installs beside the old copy", box() == 0 and (NEW / "version.txt").read_text() == "0.8.0")
    check("old name: progress, guild and settings came along", (saved / "progress.sav").read_text() == "level 9"
          and (saved / f"{WAS}/Guild.json").exists() and (saved / "Config/Windows/GameUserSettings.ini").exists())
    check("old name: the old copy stays until the new game opens", (OLD / OLD_EXE).exists() and (OLD / OLD_LAUNCHER).exists())
    now, launcher = links(), str(NEW / "PRYORS Launcher.exe")
    check("old name: shortcuts open the new game", now["Desktop/PRYORS.lnk"][0] == launcher and now["Start/PRYORS.lnk"][0] == launcher
          and "Desktop/" + OLD_LINK not in now)
    check("old name: the player's own shortcut keeps name and options", now["Desktop/4x3 esticado.lnk"] ==
          [str(NEW / "game/Pryors/Binaries/Win64/Pryors.exe"), "-fullscreen -ResX=1280 -ResY=960", launcher + ",0"])
    check("old name: other shortcuts are not touched", now["Desktop/outro.lnk"] == other)
    check("old name: only the new entry is in the list of apps", key("PRYORS") == str(NEW) and key(WAS) is None)

    (saved / "progress.sav").write_text("level 10")
    check("old name: second run changes nothing", box(exe=NEW / "PRYORS Launcher.exe") == 0 and (OLD / OLD_EXE).exists() and links() == now
          and (saved / "progress.sav").read_text() == "level 10")
    (OLD / "my photo.txt").write_text("mine")
    opened(NEW)
    check("old name: the old copy goes after the first start", box(exe=NEW / "PRYORS Launcher.exe") == 0
          and [p.name for p in OLD.iterdir()] == ["my photo.txt"] and not (NEW / "previous.txt").exists())
    publish("0.8.1")
    check("old name: later updates keep the progress", box(exe=NEW / "PRYORS Launcher.exe") == 0 and (saved / "progress.sav").read_text() == "level 10")

    # Played the old copy again after the change.
    old_copy()
    check("newer progress: installed", box() == 0)
    opened(NEW)
    late = time.time() + 60
    os.utime(OLD / OLD_SAVED / "progress.sav", (late, late))
    check("newer progress: the old copy is kept", box() == 0 and (OLD / OLD_SAVED / "progress.sav").exists())

    # The power goes after the swap and before the registration.
    old_copy()
    check("interrupted: installed", box() == 0)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\PRYORS")
    key(WAS, OLD)
    (START / "PRYORS.lnk").unlink()
    link(DESKTOP / OLD_LINK, OLD / OLD_LAUNCHER)
    check("interrupted: the next run finishes the registration", box() == 0 and key("PRYORS") == str(NEW) and key(WAS) is None
          and {"Desktop/PRYORS.lnk", "Start/PRYORS.lnk"} == set(links()))

    retry_migration()

    # Another disk or folder, and no registry entry.
    games = BOX / "Jogos ção"
    old_copy(games / WAS)
    check("other folder: installs beside it", box() == 0 and (games / "PRYORS/version.txt").exists() and not NEW.exists())
    old_copy(register=False)
    check("no registry entry: the usual folder is found", box() == 0 and (saved / "progress.sav").read_text() == "level 9")

    # Uninstall right after the change.
    check("uninstall: removes both copies, entries and shortcuts", box("--uninstall", exe=NEW / "PRYORS Launcher.exe") == 0
          and not OLD.exists() and not (NEW / "game").exists() and not links() and key("PRYORS") is None)
    wait_for_removal(NEW)
    check("uninstall: the new folder is gone", not NEW.exists())

    # A computer that never had the game.
    old_copy()
    shutil.rmtree(OLD)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{KEY}\{WAS}")
    check("new player: usual folder and two shortcuts", box() == 0 and set(links()) == {"Desktop/PRYORS.lnk", "Start/PRYORS.lnk"} and key("PRYORS") == str(NEW))


WORK.mkdir(parents=True)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Feed)
SOURCE = f"http://127.0.0.1:{server.server_port}/"
SETUP = WORK / "PRYORS-Setup.exe"
LAUNCHER = HOME / "PRYORS Launcher.exe"
SAVE = HOME / "game/Pryors/Saved/progress.sav"
try:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "Tools/Installer/Build-Installer.ps1"),
                    "-Repository", "example/example", "-Output", str(SETUP)], check=True)
    check("the installer fits in a Discord message", SETUP.stat().st_size < 2_000_000)
    if sys.argv[1:] == ["--retry-only"]:
        retry_migration()
        raise SystemExit(0)

    publish("1.0.0")
    check("first installation", run() == 0 and installed() == ("1.0.0", "1.0.0") and LAUNCHER.exists())
    check("no leftovers", not any((HOME / n).exists() for n in ("old", "next", "download")))

    SAVE.parent.mkdir(parents=True)
    SAVE.write_text("level 7")
    ASKED.clear()
    check("same version downloads nothing", run(exe=LAUNCHER) == 0 and [a[0] for a in ASKED] == ["latest.json"])

    publish("1.0.1")
    CUT = 300000
    ASKED.clear()
    check("update continues after a dropped connection", run(exe=LAUNCHER) == 0 and installed() == ("1.0.1", "1.0.1")
          and any(a[1] and a[1] != "bytes=0-" for a in ASKED))
    check("update keeps the progress", SAVE.read_text() == "level 7")
    check("update removes old files", not (HOME / "game/only-1.0.0.txt").exists())

    publish("1.0.2", sha256="0" * 64)
    check("damaged download keeps the game", run() == 2 and installed() == ("1.0.1", "1.0.1") and SAVE.exists())
    publish("1.0.2", {"PRYORS/Pryors/Binaries/Win64/Pryors.exe": b"bad", "PRYORS/../../../escaped.txt": b"bad"})
    check("zip cannot write outside its folder", run() == 2 and installed()[0] == "1.0.1" and not list(WORK.rglob("escaped.txt")))
    publish("1.0.2", {"PRYORS/readme.txt": b"no game"})
    check("zip without the game is refused", run() == 2 and installed()[0] == "1.0.1")
    publish("1.0.2", file="../other.zip")
    check("unsafe file name is refused", run() == 2 and installed()[0] == "1.0.1")
    FILES.pop("latest.json")
    check("no connection keeps the game", run() == 2 and installed()[0] == "1.0.1")

    (HOME / "game").rename(HOME / "old")
    publish("1.0.1")
    check("interrupted swap recovers the game", run() == 0 and installed()[0] == "1.0.1" and SAVE.read_text() == "level 7")

    other = WORK / "fotos"
    (other / "game").mkdir(parents=True)
    (other / "game/ferias.txt").write_text("mine")
    check("a folder with other files is refused and untouched", run("--dir", str(other), exe=SETUP) == 2
          and [p.name for p in other.rglob("*")] == ["game", "ferias.txt"])
    check("a protected folder is refused", run("--dir", str(pathlib.Path(os.environ["WINDIR"]) / "PryorsTest"), exe=SETUP) == 2)

    (HOME / "my photo.txt").write_text("mine")
    check("uninstall", run("--uninstall", exe=LAUNCHER) == 0 and not (HOME / "game").exists())
    wait_for_removal(LAUNCHER)
    check("uninstall removes the launcher and nothing else", [p.name for p in HOME.iterdir()] == ["my photo.txt"])
    migration()
    print("PASS installer")
finally:
    server.shutdown()
    for name in (rf"{KEY}\PRYORS", rf"{KEY}\{WAS}", KEY, r"Software\PRYORS-Test"):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)
        except OSError:
            pass
    shutil.rmtree(WORK, ignore_errors=True)
