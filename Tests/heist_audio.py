"""Run solo and listen/client heist audio regression with a real audio device.

Run with ``python Tools/RunTest.py -n 2 -- python -B Tests/heist_audio.py --development``.
The test intentionally does not pass ``-NoSound`` or ``-nullrhi``.
"""
import re
import socket
import tempfile
import time
from pathlib import Path

import open_bay as bay
import heist_network as h

h.bay = bay
HOST, CLIENT = "audio_host", "audio_client"
EVENTS = ("A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3",
          "C1", "C2", "C3", "D1", "D2", "D3")


def check(condition, *details):
    if not condition:
        raise AssertionError(details)


def start(who, url, *, port=None):
    options = [
        "-game", "-FullHouses", "-AudioMixer", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
        "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoCrashDialog", "-NoSplash",
        "-NoLogTimes", "-forcelogflush", "-multiprocess", "-windowed", "-RenderOffscreen",
        "-ResX=960", "-ResY=600", "-ExecCmds=t.MaxFPS 35" + ("" if who == CLIENT else ",Pryors.TestHeistAudio"),
        "-HeistAudioTest", "-unattended", "-nop4", "-NoMCP",
        "-ini:Engine:[SystemSettings]:r.ShadowQuality=0",
        "-ini:Engine:[SystemSettings]:r.DynamicGlobalIlluminationMethod=0",
        f"-UserDir={bay.folder / who}", f"-abslog={bay.folder / (who + '.log')}",
        "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
    ]
    if port is not None:
        options.extend((f"-port={port}", "-MULTIHOME=127.0.0.1"))
    check("-NoSound" not in options and "-nullrhi" not in options, options)
    bay.sessions[who] = bay.launch_game([*bay.launch, url, *options], cwd=bay.ROOT,
                                        creationflags=bay.subprocess.CREATE_NO_WINDOW)


def log(who):
    path = bay.folder / f"{who}.log"
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def wait_log(who, token, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        process = bay.sessions[who]
        if process.poll() is not None:
            raise RuntimeError(f"{who} exited before {token}\n{log(who)[-5000:]}")
        text = log(who)
        if token in text:
            return text
        time.sleep(.15)
    raise TimeoutError(f"{who}: missing {token}\n{log(who)[-5000:]}")


def validate_log(who, text, net):
    check("Fatal error:" not in text and "Ensure condition failed" not in text, who, "engine error")
    plays = re.findall(rf"HEIST_AUDIO play ([A-D]\d) net={net}\b", text)
    missing = [event for event in EVENTS if event not in plays]
    check(not missing, who, "events missing", missing, "played", plays)
    for cue in ("A2", "C1"):
        stops = text.count(f"HEIST_AUDIO stop {cue} net={net}")
        check(stops == plays.count(cue), who, cue, "unbalanced loops", stops, plays)
    check(plays.count("C1") == 1 and plays.index("C1") > plays.index("C3"), who, "alarm timing", plays)
    if net != 3:
        silent = text.split("HEIST_AUDIO silent_begin ", 1)[1].split("HEIST_AUDIO silent_end ", 1)[0]
        check("HEIST_AUDIO play C1 " not in silent, who, "silent alarm produced a cue")
    check(plays.index("A3") < plays.index("A4") < plays.index("B1"), who, "vault order", plays)
    check(plays.count("D2") == plays.count("D3") == 2, who, "lid contacts", plays)
    print(f"PASS {who}: {len(plays)} sound starts, drill and alarm stops, silent alarm", flush=True)


def shutdown():
    for process in bay.sessions.values():
        if process.poll() is None:
            process.terminate()
    for process in bay.sessions.values():
        if process.poll() is None:
            process.wait(30)
    bay.sessions.clear()


def solo():
    start("solo", "/Game/Pryors/Maps/PortoGaia?Profile=0")
    text = wait_log("solo", "HEIST_AUDIO PASS", 80)
    validate_log("solo", text, 0)


def paired(port):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(("127.0.0.1", port))
    start(HOST, "/Game/Pryors/Maps/PortoGaia?listen?Profile=0", port=port)
    wait_log(HOST, "HEIST_AUDIO listening net=2", 100)
    start(CLIENT, f"127.0.0.1:{port}?Profile=0")
    text_host = wait_log(HOST, "HEIST_AUDIO PASS net=2", 150)
    text_client = wait_log(CLIENT, "HEIST_AUDIO play D3 net=3", 15)
    validate_log(HOST, text_host, 2)
    validate_log(CLIENT, text_client, 3)


def main():
    check(bay.args.development and not bay.args.executable, "use Development")
    root = bay.OUTPUT / "heist-audio"
    root.mkdir(exist_ok=True, parents=True)
    bay.folder = Path(tempfile.mkdtemp(prefix="net-", dir=root))
    print("Audio logs", bay.folder, flush=True)
    try:
        solo()
        shutdown()
        paired(bay.args.port)
    finally:
        shutdown()
    print("PASS Heist audio solo and multiplayer", flush=True)


if __name__ == "__main__":
    main()
