"""Run python Tools/RunTest.py -n 1 -- Tests/city_audio.py [PortoGaia Marina TestZone]."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
import soundfile as sf
from scipy import signal

from pryors_editor import ROOT, launch_game


def check(city, out):
    user = out / "user"
    log = out / "run.log"
    engine = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
    command = [
        str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
        str(ROOT / "Pryors.uproject"), f"/Game/Pryors/Maps/{city}?Admin?Profile=1",
        "-game", "-unattended", "-AudioMixer", "-RenderOffscreen", "-windowed",
        "-ResX=640", "-ResY=360", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
        "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoSplash", "-NoCrashDialog",
        "-nop4", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
        "-CityAudioTest", "-ExecCmds=t.MaxFPS 60,Pryors.TestCityAudio",
        f"-UserDir={user}", f"-abslog={log}",
    ]
    job = launch_game(command, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        digest = hashlib.sha256(job.pryors_module.read_bytes()).hexdigest()
        (out / "module.txt").write_text(digest, encoding="ascii")
        job.wait(timeout=180)
    finally:
        if job.poll() is None:
            job.kill()
            job.wait()
    if job.returncode:
        raise RuntimeError(f"Unreal test failed. See {log}")
    measure(city, out)


def measure(city, out):
    log = out / "run.log"
    text = log.read_text(encoding="utf-8", errors="replace")
    assert not re.search(r"Fatal error|Ensure condition failed|Accessed None|Failed to load.*/Audio/", text), log
    assert "Audio Buffer Underrun" not in text.partition("CITY_AUDIO t=0")[2].partition("CITY_AUDIO t=20")[0], log
    digest = (out / "module.txt").read_text(encoding="ascii")
    rows = re.findall(r"CITY_AUDIO t=(\d+) cue=(\w+) gain=([\d.]+) filter=\d+ music=(\d+) environment=(\d+)", text)
    assert rows and all(m == "0" and not cue.startswith("Music_") for _, cue, _, m, _ in rows), log
    for second, gain, environment in [(2, .12, 25), (7, .0536, 25), (11, .12, 25), (15, .12, 0), (19, .12, 25)]:
        voices = [row for row in rows if int(row[0]) == second]
        for loop in ("Street_Breeze", "Street_Leaves"):
            assert sum(row[1] == loop for row in voices) == 1, (second, voices, log)
        _, _, volume, _, env = next(row for row in voices if row[1] == "Street_Breeze")
        assert abs(float(volume) - gain) < .001 and int(env) == environment, voices
    cues = {row[1] for row in rows}
    assert "Cave_Street" in cues and "SFX_Harbour" not in cues, cues
    assert len({cue.split("_")[1] for cue in cues if re.fullmatch(r"Street_\w+_\d", cue)}) >= 2, cues
    mix, rate = sf.read(out / "user/Saved/CityAudio.wav", always_2d=True)
    assert len(mix) > 19 * rate and np.max(np.abs(mix)) < .9999, log
    # UE sends the cutoff to the active sound on the mixer thread. The component retains
    # its initial value, so measure the top end in the recorded output instead.
    high = signal.sosfilt(signal.butter(4, 2000, fs=rate, btype="high", output="sos"), mix, axis=0)

    def windows(audio):
        return [20 * np.log10(max(1e-8, np.mean(audio[t*rate:(t+2)*rate]**2)**.5)) for t in (1, 5, 9, 13, 17)]

    levels, treble = windows(mix), windows(high)
    print(city, digest, sorted(cues), "RMS dBFS", np.round(levels, 1), flush=True)
    print("Above 2 kHz", np.round(treble, 1), flush=True)
    assert treble[1] < np.median([treble[0], treble[2], treble[4]]) - 8, log
    assert levels[1] < np.median([levels[0], levels[2], levels[4]]) - 3 and levels[3] < min(levels[0], levels[2], levels[4]) - 20, log


if __name__ == "__main__":
    maps = ["PortoGaia", "Marina", "TestZone"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("maps", nargs="*")
    chosen = parser.parse_args().maps or maps
    if not set(chosen) <= set(maps):
        parser.error("Choose PortoGaia, Marina or TestZone")
    for city in chosen:
        folder = Path(tempfile.mkdtemp(prefix=f"city-audio-{city}-", dir=ROOT / "output"))
        print(folder, flush=True)
        check(city, folder)
