"""Development loopback visits. Reserve two instances, or three with --transfer."""
import argparse
from contextlib import ExitStack
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import urllib.request
import uuid

from pryors_editor import ROOT, launch_game


def port(kind):
    with socket.socket(type=kind) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
    proc.wait(timeout=120)


def wait(proc, condition, label):
    end = time.monotonic() + 150
    while time.monotonic() < end and proc.poll() is None:
        if condition():
            print("PASS", label, flush=True)
            return
        time.sleep(.5)
    raise RuntimeError(f"{label} incomplete, exit {proc.poll()}")


def run(transfer=False):
    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise RuntimeError(f"Run through Tools/RunTest.py -n {3 if transfer else 2}")
    home = next(p for p in (ROOT, *ROOT.parents) if (p / "Services/Guilds").is_dir())
    slot = "visit" + uuid.uuid4().hex[:12]
    folder = ROOT / "output" / slot
    folder.mkdir(parents=True)
    print(folder, flush=True)
    editor = Path(os.environ.get("UE_ROOT") or "E:/EpicGames/UE_5.9") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    api = port(socket.SOCK_STREAM)
    game = port(socket.SOCK_DGRAM)
    url = f"http://127.0.0.1:{api}"
    local = home / "Services/Guilds/local"
    http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with ExitStack() as cleanup:
        data = cleanup.enter_context(tempfile.TemporaryDirectory(dir=folder))
        service = subprocess.Popen(["node", str(local / "server.mjs"), "--data", data, "--port", str(api)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cleanup.callback(stop, service)

        def call(route, payload=None, auth=None):
            headers = {"Content-Type": "application/json"}
            if auth:
                headers["Authorization"] = "Bearer " + auth
            body = json.dumps(payload).encode() if payload is not None else None
            request = urllib.request.Request(url + "/v1/" + route, body, headers)
            with http.open(request, timeout=5) as response:
                return json.load(response)

        def ready():
            try:
                return call("health")["ok"]
            except OSError:
                return False

        wait(service, ready, "disposable service")
        subprocess.run(["node", str(local / "match-key.mjs"), "test", "--data", data],
                       check=True, stdout=subprocess.DEVNULL)
        def create(name, target):
            user = call("players", {"alias": name})
            identity = target / "Guild.json"
            cleanup.callback(identity.unlink, missing_ok=True)
            identity.write_text(json.dumps({**user, "key": call("key")["ed25519"], "url": url}), encoding="utf-8")
            return lambda: call("progress", auth=user["secret"])

        profile = create("Harbour", folder)

        def launch(name, target, *options):
            log = folder / (name + ".log")
            args = [str(editor), str(ROOT / "Pryors.uproject"), target, *options, "-NullRHI", "-unattended",
                    "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding", "-NoAnalytics", "-NoSteam",
                    "-NoSaveConfig", "-NoPryorsBooking", "-NoAssetRegistryCacheWrite", "-multiprocess",
                    "-forcelogflush", "-ExecCmds=t.MaxFPS 30", f"-PryorsGuild={url}", f"-abslog={log}",
                    f"-UserDir={folder / name}", f"-ModelContextProtocolPort={port(socket.SOCK_STREAM)}"]
            proc = launch_game(args, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cleanup.callback(stop, proc)
            return proc, lambda: log.read_text(errors="replace") if log.exists() else ""

        initial = profile()
        if not transfer:
            practice, practice_log = launch("practice", "/Game/Pryors/Maps/TestZone?Admin?Parque", "-game",
                                            f"-GuildTestSlot={slot}", "-PryorsOnline")
            wait(practice, lambda: "PRYORS_SOCIAL verified=1" in practice_log(), "practice identity")
            stop(practice)
            after = profile()
            fields = ("credits", "carried", "weapons", "weaponResearch", "weaponRevision", "visiting")
            assert all(initial[k] == after[k] for k in fields) and not after["visiting"]
            print("PASS practice leaves online profile unchanged", flush=True)
        server, match_log = launch("city", "/Game/Pryors/Maps/PortoGaia", "-server", f"-port={game}",
                                   "-MULTIHOME=127.0.0.1", f"-PryorsMatchKey={data}/match-test.key",
                                   f"-PryorsAddress=127.0.0.1:{game}", *(["-PryorsTransferTest"] if transfer else []))
        wait(server, lambda: "PRYORS_CITY open http=200" in match_log(), "city registered")

        def join(name, alias, test_slot):
            peer, read = launch(name, f"127.0.0.1:{game}?Profile=0?PryorsName={alias}", "-game",
                                f"-GuildTestSlot={test_slot}", "-PryorsOnline")
            assert peer.pryors_module == server.pryors_module
            return peer, read

        guest, departing = join("guest", "Harbour", slot)
        wait(guest, lambda: "PRYORS_PROGRESS visit open players=1" in match_log() and profile()["visiting"],
             "one verified online visit")
        if transfer:
            def reached(marker):
                log = match_log()
                error = re.search(r"PRYORS_TRANSFER failed phase=\d+ check=[a-z-]+", log)
                if error:
                    raise RuntimeError(error[0])
                return "PRYORS_TRANSFER " + marker in log

            wait(server, lambda: reached("first"), "first participant ready")
            other = ROOT / "output" / (slot + "b")
            other.mkdir()
            cleanup.callback(other.rmdir)
            receiver = create("Estuary", other)
            second = receiver()
            assert not initial["weapons"] and not second["weapons"] and not second["sold"]
            partner, receipt = join("partner", "Estuary", other.name)
            for step in ("hidden preserved", "pickup copies=1 reach=closed", "handoff copies=1 loaded=7", "dock price="):
                wait(server, lambda: reached(step), step)
            price = int(re.search(r"PRYORS_TRANSFER dock price=(\d+)", match_log())[1])
            assert price >= 950
            paid = second["credits"] + price
            wait(guest, lambda: f'PRYORS_CITY payout=-9 saved=1 credits={initial["credits"]} value=0 ' in departing(),
                 "unsold cargo departure paid nothing")
            wait(partner, lambda: f"PRYORS_CITY payout=0 saved=1 credits={paid} value={price} " in receipt(),
                 "owner received one dock sale")
            wait(server, lambda: not receiver()["visiting"], "dock departure saved")
            stop(partner)
            stop(guest)
            wait(server, lambda: reached("closed"), "both visits closed")

            def reconcile(expected_cargo):
                sender, buyer = profile(), receiver()
                assert not sender["visiting"] and not buyer["visiting"]
                assert sender["credits"] == initial["credits"] and sender["sold"] == initial["sold"]
                assert buyer["credits"] == paid and buyer["sold"] == price
                assert not sender["weapons"] and not buyer["carried"] and sender["carried"] == expected_cargo
                assert buyer["weapons"] == [{"design": 0, "level": 1, "loaded": 7, "carried": True}]

            reconcile([{"k": 64, "n": 1}])
            guest, _ = join("returnA", "Harbour", slot)
            wait(guest, lambda: profile()["visiting"], "sender returned")
            partner, _ = join("returnB", "Estuary", other.name)
            wait(server, lambda: reached("rejoined copies=1 loaded=7"), "one owner after both returned")
            stop(partner)
            stop(guest)
            wait(server, lambda: not profile()["visiting"] and not receiver()["visiting"], "second close")
            reconcile([])
        else:
            assert practice.pryors_module == server.pryors_module
            stop(guest)
        wait(server, lambda: not profile()["visiting"], "durable close before expiry")
        final = profile()
        assert final["credits"] == initial["credits"]
        assert "PRYORS_PROGRESS refused" not in match_log()
        assert not list((folder / "city").rglob("*.json.bad"))
        print("PASS no credit drift or refused saves", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transfer", action="store_true")
    run(**vars(parser.parse_args()))
