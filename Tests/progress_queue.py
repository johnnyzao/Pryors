"""Exercise the dedicated server journal with a disposable loopback receipt service."""
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pryors_editor import ROOT, launch_game


class Receipts(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply(200, {})

    def do_POST(self):
        if self.path != "/v1/match/save":
            return self.reply(404, {})
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        number = body["id"]
        self.server.calls.append(number)
        if number == "group001" and self.server.calls.count(number) == 1:
            return self.reply(200, {})
        if number == "group002":
            return self.reply(409, {"code": "visit_ended", "ended": ["A"]})
        rows = [{"player": p["player"], "credits": 0} for p in body["players"]]
        self.reply(200, {"save": number, "players": rows})


def run():
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise RuntimeError("Run through Tools/RunTest.py -n 1")
    folder = ROOT / "output" / ("progress-queue-" + uuid.uuid4().hex)
    folder.mkdir()
    print(folder, flush=True)
    editor = Path(os.environ.get("UE_ROOT") or "E:/EpicGames/UE_5.9") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    marker = folder / "fixture.txt"
    marker.write_text("test" + uuid.uuid4().hex + "fixture", encoding="ascii")
    with ThreadingHTTPServer(("127.0.0.1", 0), Receipts) as api:
        api.calls = []
        threading.Thread(target=api.serve_forever, daemon=True).start()

        def boot(index, done):
            with socket.socket(type=socket.SOCK_DGRAM) as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            log = folder / f"server{index}.log"
            args = [str(editor), str(ROOT / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone",
                    "-server", "-MULTIHOME=127.0.0.1", f"-port={port}", "-NullRHI", "-unattended",
                    "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding", "-NoAnalytics", "-NoSteam",
                    "-NoSaveConfig", "-forcelogflush", f"-UserDir={folder / 'user'}", f"-abslog={log}",
                    f"-PryorsMatchKey={marker}", f"-PryorsGuild=http://127.0.0.1:{api.server_port}"]
            proc = launch_game(args, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                end = time.monotonic() + 120
                while time.monotonic() < end and proc.poll() is None:
                    if log.exists() and done(log.read_text(errors="replace")):
                        return proc.pryors_module
                    time.sleep(.25)
                raise RuntimeError(f"Journal stage {index} incomplete, exit {proc.poll()}")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=120)

        module = boot(1, lambda log: "PRYORS_PROGRESS on=1 waiting=0" in log)
        journals = [p for p in (folder / "user").rglob("MatchQueue/*") if p.is_dir()]
        assert len(journals) == 1, "Expected a single journal in the isolated user directory"
        journal = journals[0]
        original = {}
        for i, people in enumerate(("A", "AB", "BC", "D", "C"), 1):
            number = f"group{i:03}"
            rows = [{"player": p, "visit": "visit" + p, "seq": i} for p in people]
            path = journal / f"{i:08}-{number}.json"
            path.write_text(json.dumps({"id": number, "players": rows}), encoding="ascii")
            original[i] = path.read_bytes()
        second = boot(2, lambda log: "PRYORS_PROGRESS on=1 waiting=5" in log and not list(journal.glob("*.json")))
        assert second == module
        assert api.calls == ["group001", "group001", "group002", "group004"], api.calls
        assert sorted(p.read_bytes() for p in journal.glob("*.bad")) == sorted(original[i] for i in (2, 3, 5))
        api.shutdown()
        print("PASS incomplete receipt retried, linked snapshots archived intact, independent save confirmed")


if __name__ == "__main__":
    run()
