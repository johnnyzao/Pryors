"""Run via Tools/RunTest.py -n 1. Capture the ordinary third-person interaction view."""
from porto_loot import EXE, settings
from porto_loot_plan import check_coverage, targets
import re
import subprocess
import time

from pryors_editor import launch_game


def run():
    options, folder = settings("porto-interiors-")
    log = folder / "walk.log"
    args = [EXE, options.project, f"{options.level}?Profile=0", "-game",
            "-NoLiveCoding", "-NoSteam", "-NoSound", "-unattended", "-NoMCP",
            "-nop4", "-NoSaveOnExit", "-nosplash", "-NoAnalytics", "-RenderOffscreen",
            "-ResX=1280", "-ResY=720", "-windowed", "-forceflush", "-ExecCmds=t.MaxFPS 30",
            "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            f"-abslog={log}", f"-UserDir={folder}/user", f"-PryorsPortoLootShots={folder}"]
    if options.full_houses:
        args.append("-FullHouses")
    p = launch_game(args, allow_copy=True, cwd=options.project.parent, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic() + 480
        while time.monotonic() < deadline and p.poll() is None:
            if log.exists():
                source = log.read_text("utf8", errors="replace")
                result = re.search(r"PORTO_LOOT visits=(\d+) reachable_sites=(\d+)", source)
                if result:
                    print(result.group(), flush=True)
                    names = set(re.findall(r"PORTO_LOOT visited=(\w+)", source))
                    missing = names - {p.stem for p in folder.glob("*.png")}
                    assert not missing, missing
                    sites = check_coverage(source, options.landmarks, options.spread)
                    expected = targets(source, sites)
                    assert names == expected, sorted(expected ^ names)
                    assert len(names) == int(result[1]) == int(result[2])
                    print(f"PASS {len(sites)} sites, {len(expected)} independent pickup views")
                    return
            time.sleep(2)
        raise RuntimeError(f"No walk result in {log}")
    finally:
        if p.poll() is None:
            p.terminate()
        p.wait()


if __name__ == "__main__":
    run()
