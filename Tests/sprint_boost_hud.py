"""Run with python Tools/RunTest.py -n 1 -- Tests/sprint_boost_hud.py output/boost-hud-run"""
import os
from pathlib import Path
from pryors_editor import launch_game
import subprocess
import sys
import time

from field_inventory import ROOT, TESTZONE, Probe, engine_editor

out = Path(sys.argv[1]).resolve()
assert os.getenv('PRYORS_IN_QUEUE') and out.is_relative_to((ROOT/'output').resolve())
out.mkdir(parents=True)
command = [str(engine_editor()), str(ROOT/'Pryors.uproject'), TESTZONE, '-game', '-RenderOffscreen',
           '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384', '-NoSound', '-nosplash', '-nop4',
           '-NoLiveCoding', '-unattended', '-NoSteam', '-multiprocess', '-NoAssetRegistryCacheWrite',
           '-NoSaveConfig', '-NoAnalytics', '-NoCrashDialog', '-NoLogTimes', '-forcelogflush',
           '-windowed', '-ResX=1600', '-ResY=900', '-ExecCmds=t.MaxFPS 35',
           '-ModelContextProtocolPort=19484', f'-UserDir={out / "user"}', f'-abslog={out / "field.log"}',
           f'-PryorsBayProbe={out / "field.cmd"}', '-PryorsFieldTest']
with open(out/'stdout.log','wb') as stdout:
    process = launch_game(command, cwd=ROOT, stdout=stdout, stderr=subprocess.STDOUT)
    probe = Probe(process, out)
    try:
        probe.run("state", timeout=200)
        probe.until(lambda s: s["ready"] and not s["view"], "inventory ready", 20)
        probe.run("road")
        time.sleep(3)

        def finish(kind, label):
            probe.until(lambda s: s["applying"] == kind, "started use")
            state = probe.until(lambda s: not s["applying"], "completed use", 12)
            assert state["cocaine"] and state["boost_item"] == kind, state
            time.sleep(.25)
            probe.screenshot(out, label)
            print("PASS", label, state["boost_item"], flush=True)

        probe.run("trialkit 24 grant")
        probe.run("trialkit 24 use")
        finish(24, "monstro")
        probe.run("trialkit 24 0")
        probe.run("supply 18")
        state = probe.tap("B")
        probe.click("pack", state["cell"])
        assert probe.tap("Three")["hot3"] == state["supply"]
        probe.tap("Escape")
        blocked = probe.tap("Three")
        assert not blocked["applying"] and blocked["boost_item"] == 24, blocked
        probe.until(lambda s: not s["cocaine"], "boost expired", 18)
        probe.screenshot(out, "expired")
        time.sleep(2.3)
        probe.tap("Three")
        finish(18, "cocaine")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(25)
