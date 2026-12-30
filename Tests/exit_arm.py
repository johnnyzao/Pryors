"""Run via python Tools/RunTest.py -n 1 -- Tests/exit_arm.py"""
import os
from pathlib import Path
import tempfile
import numpy as np
from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]


def measure(log):
    data = log.read_text(encoding="utf-8-sig", errors="replace")
    rows = np.array([np.fromstring(line.split("EXIT_ARM ")[1], sep=" ")
                     for line in data.splitlines() if "EXIT_ARM " in line])
    assert "EXIT_ARM_DONE" in data, log
    assert data.count("PRYORS_CAR_EXIT speed=969 ") == 26, log
    for take in range(26):
        part = rows[rows[:, 0] == take]
        assert len(part) >= 20 and np.all(part[:, 1] == (take+7)%13), take
        assert part[0, 3] == 1 and not part[1:, 3].any(), take
        bones = part[:, 4:].reshape(len(part), 7, 7)
        q = bones[:, :, :4]
        q /= np.linalg.norm(q, axis=2, keepdims=True)
        steps = np.degrees(2*np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(2)), 0, 1)))
        # Fixed 60 Hz. Keep the wheel release gentle and reject a full turn
        # even if it is spread over many otherwise small steps.
        assert np.allclose(np.diff(part[:, 2]), 1/60, atol=.0001), take
        assert steps[0].max() < 5, (take, "seat snap", steps[0])
        assert steps.max() < 25, (take, "arm snap", steps.max())
        assert steps.sum(0).max() < 300, (take, "arm spin", steps.sum(0))
        print(take, int(part[0, 1]), "seat", steps[0, 1:4].round(),
              "max", steps[1:, 1:4].max(0).round(), "travel", steps[1:, 1:4].sum(0).round())


if __name__ == "__main__":
    out = Path(tempfile.mkdtemp(prefix="exit-arm-", dir=ROOT / "output"))
    log = out / "run.log"
    print(log, flush=True)
    engine = Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9"))
    game = launch_game([str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
                        str(ROOT / "Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Profile=1",
                        "-game", "-RenderOffscreen", "-ResX=960", "-ResY=540", "-unattended",
                        "-NoSound", "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoSaveConfig",
                        "-multiprocess", "-NoAssetRegistryCacheWrite", "-NoCrashDialog", "-forcelogflush",
                        "-benchmark", "-fps=60", "-ExecCmds=Pryors.TestExitArm",
                        f"-abslog={log}", f"-UserDir={out / 'user'}"], cwd=ROOT, creationflags=0x08000000)
    try:
        game.wait(timeout=420)
    finally:
        if game.poll() is None:
            game.kill()
    measure(log)
