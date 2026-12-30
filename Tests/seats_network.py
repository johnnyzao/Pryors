"""Seats in a car with two machines: an empty wheel stays empty until somebody picks it.

Run: python -B Tools/RunTest.py -n 2 -- Tests/seats_network.py [--lag 120] [--loss 3] [--keep DIR]
Compare --garage-return with --garage-return --drive-car on the same module digest.
The client presses the real keys and the host checks the seats. --keep stores the two HUD captures.
"""
from argparse import ArgumentParser
import hashlib
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import winreg
import socket
import urllib.request
import uuid
from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]
parser = ArgumentParser()
parser.add_argument("--engine-root", default=os.environ.get("UE_ROOT"))
parser.add_argument("--port", type=int, default=18533)
parser.add_argument("--lag", type=int, default=0, help="Extra packet delay in ms on both machines.")
parser.add_argument("--loss", type=int, default=0, help="Outgoing packet loss percentage on each peer.")
parser.add_argument("--keep", help="Folder inside output/ for the captures.")
parser.add_argument("--headless", action="store_true", help="Run the aim or knock pair without rendering.")
parser.add_argument("--knock-pair", action="store_true", help="Knock a van driver and revive with a syringe.")
parser.add_argument("--visual-revival", action="store_true", help="Capture a remote opponent firing after the driver revives.")
parser.add_argument("--bleed-out", action="store_true", help="Stop firing after the second knock and wait for natural bleeding.")
parser.add_argument("--split-credit", action="store_true", help="Use three Unreal instances with separate knock and finish shooters.")
parser.add_argument("--controlled-finish", action="store_true", help="Simulate finishing impacts on the server in split-credit mode.")
parser.add_argument("--aim-pair", action="store_true", help="Check proximity selection beside an owned car.")
parser.add_argument("--garage-return", action="store_true", help="Reconnect the owner in PortoGaia while a teammate drives.")
parser.add_argument("--drive-car", action="store_true", help="Request the wheel on --garage-return while the borrower is driving.")
parser.add_argument("--partial-hit", action="store_true", help="Have the third player fire once, then wait for bleeding.")
parser.add_argument("--recover-after-hit", action="store_true", help="Use a second syringe after one nonlethal shot.")
parser.add_argument("--hit-during-injection", action="store_true", help="Shoot during the second syringe use.")
parser.add_argument("--new-knock", action="store_true", help="The third player knocks the recovered victim and waits for bleeding.")
parser.add_argument("--repeat-knocker", action="store_true", help="Have the original attacker knock the revived player again.")
parser.add_argument("--squad-life", action="store_true", help="Repeat the knock after a squad mate revives the victim on foot.")
parser.add_argument("--rescue-space", choices=["wall", "corner"], help="Sweep the helper camera against solid test walls.")
args = parser.parse_args()
if args.drive_car and not args.garage_return:
    parser.error("--drive-car requires --garage-return")
if args.rescue_space:
    args.squad_life = True
if args.squad_life:
    if args.hit_during_injection or args.controlled_finish or args.aim_pair:
        parser.error("Squad rescue requires normal fire and no syringe")
    args.repeat_knocker = True
if args.garage_return:
    args.aim_pair = args.headless = True
if args.repeat_knocker:
    args.new_knock = True
if args.hit_during_injection or args.new_knock:
    args.recover_after_hit = True
if args.recover_after_hit:
    args.partial_hit = True
last_capture = "recovered" if args.recover_after_hit and not args.new_knock else "eliminated"
if args.partial_hit:
    args.split_credit = args.bleed_out = True
if args.controlled_finish and (args.bleed_out or not args.split_credit):
    parser.error("Controlled finishing requires split credit without bleeding")
if args.bleed_out or args.split_credit:
    args.visual_revival = True
if not 0 <= args.loss <= 100:
    parser.error("--loss must be between 0 and 100")
if args.visual_revival:
    if args.headless:
        parser.error("The observer needs rendering")
    args.knock_pair = True
if args.knock_pair and args.aim_pair:
    parser.error("Choose one pair scenario")
if not args.engine_root:
    version = json.loads((ROOT / "Pryors.uproject").read_text(encoding="utf-8-sig"))["EngineAssociation"]
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\EpicGames\Unreal Engine\{version}") as key:
        args.engine_root = winreg.QueryValueEx(key, "InstalledDirectory")[0]
editor = Path(args.engine_root) / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
output = ROOT / "output"
output.mkdir(exist_ok=True)
out = Path(tempfile.mkdtemp(prefix="lugares-rede-", dir=output))
peers = {}
garage_modules = set()
HOST = ["wind_start", "wind_ready", "spark_start", "spark_ready",
        "ignition_forward", "ignition_reverse", "ignition_ready",
        "driver_left", "passenger_stays", "key_takes_wheel", "key_goes_back", "outsider_gets_first_free",
        "taken_seat_refused", "click_moves", "driver_moves_while_rolling", "empty_wheel_stays_empty",
        "seat_reload_starts", "seat_reload_fills", "seat_supplies", "seat_refuses_repair_kit",
        "seat_number_takes_pistol", "seat_number_takes_rifle", "seat_damage_interrupts"]
CLIENT = ["number_needs_picker", "picker_opens", "pointer_speed", "picker_closes", "taken_click_ignored",
          "bar_marks_rifle", "bar_marks_pistol", "bar_shows_interruption"]


if args.knock_pair:
    HOST = ["alpha_syringe", "van_driver", "knock_ejected", "injecting", "syringe_revived", "syringe_walk"]
    CLIENT = ["down_outside", "revived_visible"]
    if args.visual_revival:
        HOST += ["opposite_teams", "enemy_knock", "credit_pending"]
        if args.recover_after_hit:
            HOST += ["second_injection", "credit_cleared", "revival_credit"]
            if args.new_knock:
                HOST += ["new_knock_credit", "stopped_after_knock", "bled_out", "enemy_kill_credit", "both_lives", "counted_once"]
            else:
                HOST.append("revival_counted_once")
        else:
            HOST += ["enemy_kill_credit", "counted_once"]
        if args.bleed_out and not args.recover_after_hit:
            HOST.append("bled_out")
        if args.partial_hit:
            HOST += ["nonlethal_hit", "single_round"]
        CLIENT = ["opponent_visible", "opponent_eliminated", "replicated_kill"]
        if args.split_credit:
            HOST.append("three_zero_scores")
            CLIENT = ["opponent_visible", "knocker_view", "finisher_view"]
            if not args.recover_after_hit:
                HOST.append("only_knocker" if args.bleed_out else "only_finisher")
                CLIENT.append("opponent_eliminated")
elif args.aim_pair:
    HOST = ["locked_hatch", "locked_inventory", "target_boot", "pick_no_entry", "private_wheel", "owner_access", "target_driver"]
    HOST += ["squad_hatch", "squad_passenger", "squad_driver", "squad_left"]
    HOST += ["owner_departure", "borrowed_parked", "borrowed_reentry", "borrower_return"]
    HOST += ["same_vehicle", "uninterrupted_driver"]
    CLIENT = ["bumper_not_lid", "adjacent_owned_car", "target_inventory", "target_ride"]
    if args.garage_return:
        HOST = ["owner_departure", "same_vehicle", "uninterrupted_driver", "owner_on_foot", "borrower_return"]
        CLIENT = []


service = None
slots = {}


def account_call(path, body=None, player=None):
    headers = {"Content-Type": "application/json"}
    if player:
        headers["Authorization"] = "Bearer " + player["secret"]
    req = urllib.request.Request(api + "/v1/" + path,
                                 None if body is None else json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.load(response)


if args.squad_life:
    HOST = ["alpha_syringe", "opposite_teams", "three_zero_scores", "rescue_team", "enemy_knock",
            "credit_pending", "rescue_started", "teammate_revived", "credit_cleared", "no_revival_feed_event",
            "revival_credit", "new_knock_credit", "stopped_after_knock", "bled_out", "enemy_kill_credit",
            "both_lives", "counted_once"]
    CLIENT = ["opponent_visible", "opponent_eliminated", "knocker_view", "finisher_view"]


def start(who, url, *extra):
    # Alpha ticks inventory use for every player, including the remote driver.
    if args.knock_pair:
        url += "?Alpha"
    options = ["-game", "-PryorsSeatTest", "-unattended", "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding",
               "-NoAnalytics", "-NoSteam", "-NoSaveConfig", "-multiprocess", "-NoAssetRegistryCacheWrite",
               "-NoCrashDialog", "-forcelogflush", f"-ModelContextProtocolPort={args.port + 10 + len(peers)}",
               f"-UserDir={out / who}", f"-abslog={out / (who + '.log')}"]
    if args.aim_pair:
        slot = output / ("garage" + uuid.uuid4().hex[:16])
        slot.mkdir()
        slots[who] = slot
        (slot / "Guild.json").write_text(json.dumps({**accounts[who], "key": key, "url": api}), encoding="utf-8")
        options.append(f"-GuildTestSlot={slot.name}")
        options.append("-VehicleAimPair")
    if args.garage_return:
        options.append("-GarageReturnPair")
        if who == "guest":
            url += "?Garagem=11"
    if args.knock_pair:
        options.append("-VehicleKnockPair")
    if args.visual_revival:
        options.append("-VisualRevival")
    if args.bleed_out:
        options.append("-RevivalBleed")
    if args.partial_hit:
        options.append("-PartialHit")
    if args.recover_after_hit:
        options.append("-RecoverAfterHit")
    if args.new_knock:
        options.append("-NewKnock")
    if args.repeat_knocker:
        options.append("-RepeatKnocker")
    if args.squad_life:
        options.append("-SquadLife")
        if args.rescue_space:
            options.append("-RescueCorner" if args.rescue_space == "corner" else "-RescueWall")
    if args.hit_during_injection:
        options.append("-HitDuringInjection")
    if args.split_credit:
        options.append("-SplitCredit")
        if args.controlled_finish:
            options.append("-ControlledFinish")
        if who == "host":
            url += "?MaxPlayers=4"
        if who == "finisher":
            options.append("-FinishOnly")
    if args.lag:
        options.append(f"-PktLag={args.lag}")
    if args.loss:
        options.append(f"-PktLoss={args.loss}")
    peers[who] = launch_game([str(editor), str(ROOT / "Pryors.uproject"), url, *options, *extra],
                                  cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    if args.garage_return:
        module = peers[who].pryors_module
        digest = hashlib.sha256(module.read_bytes()).hexdigest()
        print(f"Garage module {who} {module.name} {digest}", flush=True)
        garage_modules.add(digest)
        if len(garage_modules) != 1:
            raise RuntimeError("Development module changed during garage return")


def log(who):
    path = out / f"{who}.log"
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""


def wait(who, pattern, seconds):
    end = time.monotonic() + seconds
    while not re.search(pattern, log(who)):
        for name, process in peers.items():
            if process.poll() is not None:
                raise RuntimeError(f"{name} exited")
        if time.monotonic() > end:
            raise TimeoutError(f"{who}: {pattern}")
        time.sleep(.5)


passed = False
try:
    if args.aim_pair:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        api = f"http://127.0.0.1:{port}"
        service = subprocess.Popen(["node", "Services/Guilds/local/server.mjs", "--port", str(port),
                                    "--data", str(out / "service")], cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(100):
            try:
                key = account_call("key")["ed25519"]
                break
            except OSError:
                time.sleep(.2)
        else:
            raise TimeoutError("Garage identity service")
        accounts = {who: account_call("players", {"alias": alias})
                    for who, alias in [("host", "GarageHost"), ("guest", "GarageGuest")]}
        recovery = account_call("identity/recovery", {}, accounts["guest"])["code"]
    level = "PortoGaia" if args.garage_return else "TestZone"
    start("host", f"/Game/Pryors/Maps/{level}?listen?Admin?Profile=1", "-NullRHI", f"-port={args.port}", "-MULTIHOME=127.0.0.1")
    wait("host", rf"listening on port {args.port}", 300)
    start("guest", f"127.0.0.1:{args.port}?Profile=1", "-NullRHI" if (args.aim_pair or args.knock_pair) and args.headless else "-RenderOffscreen", "-windowed", "-ResX=1600", "-ResY=900",
          "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", "-ExecCmds=t.MaxFPS 45", f"-SeatShot={out / 'lugares.png'}")
    if args.split_credit:
        wait("host", r"Join succeeded:", 240)
        shots = out / "finisher-shots"
        shots.mkdir()
        start("finisher", f"127.0.0.1:{args.port}?Profile=1", "-RenderOffscreen", "-windowed", "-ResX=1600", "-ResY=900",
              "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384", "-ExecCmds=t.MaxFPS 45", f"-SeatShot={shots / 'view.png'}")
    if args.aim_pair:
        marker = "ok owner_departure" if args.garage_return else "ok borrowed_reentry"
        wait("host", rf"SEAT_TEST ({marker}|done|FAIL)", 120)
        if marker in log("host"):
            previous = peers.pop("guest")
            previous.kill()
            previous.wait()
            (slots["guest"] / "Guild.json").unlink()
            accounts["returning"] = account_call("identity/restore", {"code": recovery})
            assert accounts["returning"]["id"] == accounts["guest"]["id"]
            assert accounts["returning"]["secret"] != accounts["guest"]["secret"]
            print("PASS recovered account with fresh credentials and empty user directory", flush=True)
            intent = "?DriveCar" if args.drive_car else ""
            start("returning", f"127.0.0.1:{args.port}?Profile=1?Garagem=8{intent}", "-NullRHI")
    wait("host", r"SEAT_TEST (done|FAIL spawn)", 330 if args.aim_pair else 400)
    lines = re.findall(r"SEAT_(?:TEST|CLIENT) .*", "\n".join(log(who) for who in peers))
    if "returning" in peers:
        lines += re.findall(r"SEAT_CLIENT .*", log("guest"))
    print("\n".join(lines))
    missing = [name for name in HOST + CLIENT if not any(f" ok {name}" in line for line in lines)]
    if missing or any(" FAIL" in line for line in lines):
        raise AssertionError(f"missing or failed: {missing}")
    if args.split_credit:
        roles = re.search(r"SEAT_TEST roles knock=(\d+) finish=(\d+) victim=(\d+)", log("host"))
        if not roles or len(set(roles.groups())) != 3:
            raise AssertionError("Expected three distinct players")
        for who, role, player in (("guest", "knocker", roles[1]), ("finisher", "finisher", roles[2])):
            scores = "knock=1 finish=0" if args.bleed_out else "knock=0 finish=1"
            if args.recover_after_hit:
                scores = "knock=1 finish=1" if args.new_knock else "knock=1 finish=0"
                if args.repeat_knocker:
                    scores = "knock=2 finish=0"
            if args.new_knock:
                for frame in ("recovered", "new-knock", "eliminated"):
                    if not ((shots if who == "finisher" else out) / f"{frame}.png").is_file():
                        raise AssertionError(f"Missing {who} capture: {frame}")
            if f"ok {role}_view id={player} {scores}" not in log(who):
                raise AssertionError(f"Wrong replicated scores for {role}")
        if not (shots / f"{last_capture}.png").is_file():
            raise AssertionError("Missing finisher capture")
    if args.squad_life:
        camera = [(float(t), int(active), float(gap)) for t, active, gap in re.findall(
            r"RESCUE_CAMERA seconds=([\d.]+) helping=(\d) gap=([\d.]+)", log("finisher"))]
        if not camera or not any(active and t>=4 for t, active, _ in camera) or not any(not active for _, active, _ in camera):
            raise AssertionError("Incomplete rescue camera coverage")
        closest = min(camera, key=lambda frame: frame[2])
        print(f"Rescue camera: {len(camera)} frames, minimum head distance {closest[2]} cm at {closest[0]} s")
        if args.rescue_space:
            rising = [t for t, active, _ in camera if not active]
            if max(rising)-min(rising) < 3.5 or not all((shots / f"stand-{i}.png").is_file() for i in range(4)):
                raise AssertionError("Incomplete stand-up coverage")
            gaps = re.findall(r"RESCUE_CLEAR rear=([-\d.]+) side=([-\d.]+) body=([-\d.]+)", log("finisher"))
            if len(gaps) != len(camera):
                raise AssertionError("Missing clearance samples")
            rear, side, body = (min(map(float, column)) for column in zip(*gaps))
            print(f"{args.rescue_space} minimum clearance (cm) rear={rear} side={side} body={body}")
            if rear > 25 or (args.rescue_space == "corner" and side > 25):
                raise AssertionError("Camera did not approach each wall")
            if min(rear, side) < 12 or body < 25:
                raise AssertionError("Camera crossed the wall or body safety margin")
        if closest[2]<35:
            raise AssertionError("Camera too close to the helper's head")
        if not (shots / "rescue.png").is_file() or "SEAT_CLIENT firing" in log("finisher"):
            raise AssertionError("Expected rescue capture and no shots from the helper")
    elif args.visual_revival:
        samples = [(float(t), float(g)) for t, g in re.findall(
            r"SEAT_FLOOR time=([\d.]+) gap=([-\d.]+)", log("guest"))]
        if not samples or samples[-1][0] < 3.:
            raise AssertionError("Incomplete injection floor coverage")
        worst = min(samples, key=lambda row: row[1])
        print(f"Injection: {len(samples)} frames, minimum gap {worst[1]} cm at {worst[0]} s")
        if worst[1] < -1.2:
            raise AssertionError("Body below pavement during injection")
        for name in ("injecting", "injecting-1", "injecting-2", "injecting-3", "revived", "knocked-again", last_capture):
            if not (out / f"{name}.png").is_file():
                raise AssertionError(f"Missing observer capture: {name}")
    if args.keep:
        folder = (output / args.keep).resolve()
        if output.resolve() not in folder.parents:
            raise ValueError("--keep must stay inside output/")
        folder.mkdir(parents=True, exist_ok=True)
        for shot in out.glob("*.png"):
            shutil.copy2(shot, folder / shot.name)
    passed = True
    print(f"PASS {len(HOST) + len(CLIENT)} seat checks, lag {args.lag} ms per peer, loss {args.loss}%")
finally:
    if not passed:
        for who in peers:
            print(who, *[line for line in log(who).splitlines() if re.search(r"SEAT_|Fatal|Assertion|Join|Network", line)][-12:], sep="\n  ")
    for process in peers.values():
        if process.poll() is None:
            process.kill()
            process.wait()
    if service:
        service.terminate()
        service.wait(timeout=20)
        for slot in slots.values():
            (slot / "Guild.json").unlink(missing_ok=True)
            slot.rmdir()
        shutil.rmtree(out / "service", ignore_errors=True)
    if args.aim_pair or args.knock_pair:
        print(f"Network evidence: {out}")
    else:
        for _ in range(20):
            shutil.rmtree(out, ignore_errors=True)
            if not out.exists():
                break
            time.sleep(.5)
sys.exit(0 if passed else 1)
