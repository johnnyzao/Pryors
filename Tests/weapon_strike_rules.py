"""Keys, server combat rules (including 60/90/130 cm head/body matrix), before/after captures and 30 fps videos.

python Tools/RunTest.py -n 1 -- python Tests/weapon_strike_rules.py [--shots output/golpe-arma]
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--shots", default="", help="Folder for before/after crouched & standing captures and videos")
args = parser.parse_args()

engine = Path(os.environ.get("UE_ROOT", r"E:\EpicGames\UE_5.9"))
(ROOT / "output").mkdir(exist_ok=True)
out = Path(tempfile.mkdtemp(prefix="weapon-strike-rules-", dir=ROOT / "output"))
log = out / "run.log"

cmd = [
    str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"),
    str(ROOT / "Pryors.uproject"),
    "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1",
    "-game", "-unattended", "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding",
    "-NoAnalytics", "-NoSteam", "-ModelContextProtocolPort=19364", "-multiprocess", "-PryorsKeys", "-PryorsWeaponStrikeTest",
    "-NoBots", "-NoAssetRegistryCacheWrite", "-NoCrashDialog", "-forcelogflush",
    f"-abslog={log}", f"-UserDir={out / 'user'}", "-ExecCmds=t.MaxFPS 60",
]
if args.shots:
    shots = (ROOT / args.shots).resolve()
    (shots / "crouch").mkdir(parents=True, exist_ok=True)
    (shots / "standing").mkdir(parents=True, exist_ok=True)
    (shots / "videos").mkdir(parents=True, exist_ok=True)
    cmd += ["-RenderOffscreen", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-windowed", "-ResX=1280", "-ResY=720", f"-StrikeShots={shots.as_posix()}"]
else:
    # Standalone NullRHI skips the crouch pose used by the shoulder camera and damage volumes.
    cmd += ["-RenderOffscreen", "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384",
            "-windowed", "-ResX=960", "-ResY=540"]

game = launch_game(cmd, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW)
text, end = "", time.monotonic() + 480
try:
    while "STRIKE_RULE_TEST " not in text and game.poll() is None and time.monotonic() < end:
        time.sleep(1)
        text = log.read_text(encoding="utf-8-sig", errors="replace") if log.exists() else ""
finally:
    if game.poll() is None:
        game.kill()
print("\n".join(re.findall(r"STRIKE_RULE.*", text)) or f"no result, see {log}")
ok = "STRIKE_RULE_TEST PASS" in text
if ok and args.shots:
    shots = (ROOT / args.shots).resolve()
    # Verify every logged still/frame was captured at its exact requested age (0.150, 0.300, 0.500 s for stills).
    shot_logs = re.findall(r"STRIKE_SHOT file=(\S+) target_age=([0-9.\-]+) real_age=([0-9.\-]+)", text)
    age_bad = [(f, float(t), float(r)) for f, t, r in shot_logs if float(t) < 0.75 and abs(float(r) - float(t)) > 0.005]
    if age_bad:
        print(f"Capture age mismatch ({len(age_bad)}):", age_bad[:10])
        ok = False
    expected = []
    for b in ("raven", "hush"):
        for w in ("mk4a", "vx9", "r880"):
            for v in ("before", "after"):
                for p in ("windup", "contact", "recovery"):
                    expected.append(shots / "crouch" / f"crouch_{b}_{w}_{v}_side_{p}.png")
        for w in ("mk4a", "awx", "vx9", "lb6", "t45"):
            for v in ("before", "after"):
                for view in ("side", "front34"):
                    for p in ("windup", "contact", "recovery"):
                        expected.append(shots / "standing" / f"stand_{b}_{w}_{v}_{view}_{p}.png")
    missing = [str(p.relative_to(shots)) for p in expected if not p.is_file()]
    if missing:
        print(f"Missing {len(missing)} captures:", missing[:12])
        ok = False
    else:
        print(f"Captures written to {shots}: {len(expected)} PNGs (36 crouch before/after + 120 standing 5-family before/after)")
        # Assemble short side-by-side 30 fps game-speed MP4 videos (before vs after) for each of the 5 long-gun families x Raven & Hush.
        try:
            import imageio.v2 as imageio
            import numpy as np
            from PIL import Image, ImageDraw
            made = 0
            for b in ("raven", "hush"):
                for w in ("mk4a", "awx", "vx9", "lb6", "t45"):
                    d_bef = shots / "frames" / f"{b}_{w}_before"
                    d_aft = shots / "frames" / f"{b}_{w}_after"
                    fb = sorted(d_bef.glob("f_*.png"))
                    fa = sorted(d_aft.glob("f_*.png"))
                    if len(fb) >= 20 and len(fa) >= 20:
                        mp4 = shots / "videos" / f"stand_{b}_{w}_before_vs_after.mp4"
                        n = min(len(fb), len(fa))
                        with imageio.get_writer(str(mp4), fps=30, codec="libx264", macro_block_size=16) as wr:
                            for i in range(n):
                                ib = Image.open(fb[i]).convert("RGB").resize((640, 360))
                                ia = Image.open(fa[i]).convert("RGB").resize((640, 360))
                                canvas = Image.new("RGB", (1280, 384), (18, 18, 20))
                                canvas.paste(ib, (0, 24))
                                canvas.paste(ia, (640, 24))
                                draw = ImageDraw.Draw(canvas)
                                draw.text((12, 5), f"{b.upper()} {w.upper()} - BEFORE (15:19)  t={i/30:.2f}s", fill=(235, 228, 212))
                                draw.text((652, 5), f"{b.upper()} {w.upper()} - AFTER (improved)  t={i/30:.2f}s", fill=(235, 228, 212))
                                wr.append_data(np.asarray(canvas))
                        made += 1
            print(f"Videos written to {shots / 'videos'}: {made} MP4s (30 fps game speed, before vs after)")
            if made == 10 and (shots / "frames").is_dir():
                shutil.rmtree(shots / "frames", ignore_errors=True)
        except Exception as exc:
            print(f"Video assembly skipped: {exc}")
sys.exit(0 if ok else 1)
