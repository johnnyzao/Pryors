"""Run python Tools/RunTest.py -n 1 -- Tests/house_audio.py [1 2 3 4 5].

Record one garage cycle per layout and a trial gate in the main submix.
The first home has an open workshop, so it has no overhead door to play.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from scipy import signal
import soundfile as sf

from pryors_editor import ROOT, launch_game


def capture(home, folder):
    user = folder / "user"
    save = user / "Saved/SaveGames/Base-v1.txt"
    save.parent.mkdir(parents=True)
    save.write_text("120000,3,0,2", encoding="utf-8")
    log = folder / "run.log"
    engine = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
    command = [
        str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
        str(ROOT / "Pryors.uproject"),
        "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode",
        "-game", "-unattended", "-AudioMixer", "-RenderOffscreen", "-windowed",
        "-ResX=640", "-ResY=360", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
        "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoSplash", "-NoCrashDialog",
        "-nop4", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
        "-HouseAudioTest", "-ExecCmds=Pryors.TestHouseAudio",
        f"-ini:GameUserSettings:[Pryors.MatchSettings]:Home={home}",
        f"-UserDir={user}", f"-abslog={log}",
    ]
    job = launch_game(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        digest = hashlib.sha256(job.pryors_module.read_bytes()).hexdigest()
        (folder / "module.txt").write_text(digest, encoding="ascii")
        job.wait(timeout=180)
    finally:
        if job.poll() is None:
            job.kill()
            job.wait()
    text = log.read_text(encoding="utf-8", errors="replace")
    if (job.returncode or "HOUSE_AUDIO PASS" not in text or f"HOUSE_AUDIO choice={home} " not in text
            or re.search(r"Fatal error|Ensure condition failed|Accessed None", text)):
        raise RuntimeError(f"Unreal test failed. See {log}")
    recording = text.split("HOUSE_AUDIO choice=", 1)[1].split("HOUSE_AUDIO PASS", 1)[0]
    if "Audio Buffer Underrun" in recording:
        raise RuntimeError(f"Audio starvation during capture. Repeat when the machine is idle. See {log}")
    cues = re.findall(r"PRYORS_(?:GARAGE_DOOR|GATE)_SOUND (\w+)", recording)
    if cues != ["GarageDoor_Open", "GarageDoor_Close", "Gate_Run", "Gate_Stop"]:
        raise ValueError(f"Unexpected cue sequence {cues}. See {log}")
    return user / "Saved/HouseAudio.wav"


def measure(path):
    mix, rate = sf.read(path, always_2d=True)
    if not mix.size or np.max(np.abs(mix)) >= .9999:
        raise ValueError(f"Empty or clipped recording: {path}")
    audio = mix.mean(axis=1)
    # Match the entire cue at the in-game pitch, including its end stop.
    for cue, pitch, expected in [
        ("GarageDoor_Open", 2.06 / 1.38, 1.02), ("GarageDoor_Close", 2 / 1.38, 3.52),
        ("Gate_Run", 1, 6.8), ("Gate_Stop", 1, 10),
    ]:
        bank = "GarageDoors" if cue.startswith("Garage") else "Gate"
        reference, hz = sf.read(ROOT / "Assets/Shared/Audio" / bank / (cue + ".wav"))
        wave = signal.resample(reference, round(len(reference) * rate / hz / pitch))
        correlation = signal.correlate(audio, wave, mode="valid")
        start = np.argmax(abs(correlation))
        scale = np.linalg.norm(audio[start:start + len(wave)]) * np.linalg.norm(wave)
        score = abs(correlation[start]) / scale if scale else 0
        print(f"{cue} start={start / rate:.3f}s expected={expected:.3f}s correlation={score:.3f}")
        if score < .25 or abs(start / rate - expected) > .25:
            raise ValueError(f"Missing, mismatched or mistimed {cue}: {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("homes", type=int, nargs="*", default=list(range(1, 6)))
    args = parser.parse_args()
    if any(n not in range(1, 6) for n in args.homes):
        parser.error("Choose homes 1 through 5")
    root = ROOT / "output/house-audio-check"
    root.mkdir(exist_ok=True, parents=True)
    for n in args.homes:
        out = Path(tempfile.mkdtemp(prefix=f"home{n}-", dir=root))
        print(out, flush=True)
        measure(capture(n, out))
