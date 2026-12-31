"""Run via python Tools/RunTest.py -n 1 -- Tests/reload_contacts.py output/<run>."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import numpy as np
from pryors_editor import run_game
from test_weapon_bank import CONTACTS, EMPTY_CONTACTS, MADE

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
parser.add_argument("--read", action="store_true")
args = parser.parse_args()
out = args.folder.resolve()
assert out.is_relative_to(root/"output")
if not args.read:
    assert os.getenv("PRYORS_IN_QUEUE")
    out.mkdir(parents=True)
    editor = Path(os.getenv("UE_ROOT") or "E:/EpicGames/UE_5.9") / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    with (out/"stdout.log").open("wb") as stream:
        run_game([str(editor), str(root/"Pryors.uproject"), "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit",
                  "-game", "-unattended", "-AudioMixer", "-NoMCP", "-NoLiveCoding", "-NoSteam", "-NoAnalytics",
                  "-NoSaveConfig", "-nosplash", "-nop4", "-multiprocess", "-NoBots", "-NoPryorsFicha",
                  "-RenderOffscreen", "-windowed", "-ResX=640", "-ResY=360", "-UseFixedTimeStep", "-FPS=60",
                  "-PryorsPoseMotionTest", "-PoseShells", "-PoseDrawn", "-ReloadContactsTest",
                  "-PryorsReloadAudioProbe", "-PryorsCylinderProbe", "-forcelogflush", f"-abslog={out/'run.log'}", f"-UserDir={out/'user'}"],
                 cwd=root, stdout=stream, stderr=subprocess.STDOUT, timeout=900, check=True)

log = (out/"run.log").read_text(encoding="utf8", errors="replace")
assert "PRYORS_TEST PASS shell_reload" in log and "Ensure condition failed" not in log
cases = re.split(r"SHELL_CASE (\w+) ammo=\d+ wanted=\d+ ok=1", log)
assert len(cases)==113, cases[1::2]
designs = {"mk4":("MK4A",0),"ka47":("KA47",4),"px9":("PX9S",1),"mx7":("MX7",5),"vx9":("VX9",7),"hawk":("DesertHawk",8),
           "gr12":("GR12",6),"gr12empty":("GR12",6),"t45":("T45",10),"lb6":("LB6",11),"g200":("G200",12),"r38":("R38",9),"bolt":("AWX",3)}


def heard(starts, contacts, made):
    """When each contact of the take is heard, by the clock of the game. On the Masterwork every contact has its own piece."""
    whole = [float(clock)-float(offset) for _,clock,_,offset,_,_ in starts]
    assert len(starts)==(1 if float(starts[0][5])>=made-.001 else len(contacts)), starts
    return np.array(contacts)+(whole if len(starts)>1 else whole*len(contacts))


failed = []
for data, name in zip(cases[::2],cases[1::2]):
    key = name.removesuffix("_l")
    waves = re.findall(r"RELOAD_WAVE name=(\w+) local=1 time=([.\d]+) until=([.\d]+) offset=([-.\d]+) piece=(\d) seconds=([.\d]+)",data)
    starts = [w[:4] for w in waves]
    gun = key.removesuffix("top")
    if gun in designs:
        model, design = designs[gun]
        empty = gun=="gr12empty"
        assert waves and all(re.fullmatch(f"Weapon_{model}_{'ReloadEmpty' if empty else 'Reload'}_\\d",w[0]) for w in waves), (name,waves)
        assert [int(w[4]) for w in waves]==list(range(len(waves))), (name,waves)
        contacts, seconds = EMPTY_CONTACTS if empty else CONTACTS[model], float(waves[0][5])
        audio = heard(waves, contacts, MADE[model])-(float(waves[0][2])-seconds)
        if gun=="r38":
            rows = [{k:float(v) for k,v in re.findall(r"(now|deg|rounds|seat|air)=([-.\d]+)",line)} for line in re.findall(r"CYLINDER who=\S+ local=1 (.*)",data)]
            drawn = np.array([next(r["now"] for a,r in zip(rows,rows[1:]) if a["deg"]>0 and r["deg"]<=0)-(float(waves[0][2])-seconds)])
        elif gun=="bolt":
            frames = [dict(re.findall(r"(\w+)=([^ ]+)",line)) for line in re.findall(rf"SHELL_FRAME {name} (.*)",data)]
            drawn = np.array([next(float(r["phase"]) for r in frames if float(r["t"])>0 and float(r["phase"])>=t) for t in (.24,.70,.875,.96)])*seconds
        else:
            rows = re.findall(rf"RELOAD_POSE design={design} phase=([.\d]+) dropped=(\d) hidden=(\d) z=([-\d.]+)",data)
            release = next(float(t) for t,d,h,z in rows if d=="1" and h=="1")
            seat = next(float(t) for t,d,h,z in rows if float(t)>.6 and h=="0" and float(z)>=-.02)
            # The G-200 opens with several handling ticks. Its measured contact is the belt going in.
            drawn = np.array([seat] if gun=="g200" else [release,seat,.841] if empty else [release,seat])*seconds
        delta = (audio-drawn)*1000
        print(name, f"{seconds:.2f} s, sound against the hand ms", delta.round(1))
        if np.max(abs(delta))>=35: failed.append((name,delta.round(1).tolist()))
    if key in ("one","six","shots"):
        expected = ["Weapon_R880_Reload"]*{"one":1,"six":6,"shots":0}[key]
        assert [x[0][:-2] for x in starts]==expected,(name,starts)
        rows = [dict(re.findall(r"(\w+)=([^ ]+)",line)) for line in re.findall(rf"SHELL_FRAME {name} (.*)",data)]
        for i,(wave,clock,until,offset) in enumerate(starts):
            contact = CONTACTS["R880"][0] + float(clock)-float(until)+.55-float(offset)
            cycle = [r for r in rows if int(r["on"]) and i*.55+.01 < float(r["t"]) <= (i+1)*.55+.01]
            # The hand brings two shells at a time, each a hull and a head.
            drawn = next(float(r["t"])-i*.55 for r in cycle if float(r["phase"])>=.74 and int(r["drawn"])>=2)
            error = (contact-drawn)*1000
            print(name,i+1,"gate ms",round(error,1))
            assert abs(error)<35, (name,contact,drawn)
        if key!="one":
            def crossings(field, test):
                return [float(b["t"]) for a,b in zip(rows,rows[1:]) if test(float(a[field]),float(b[field]))]
            begin = crossings("sound",lambda a,b:b and a!=b)
            opened = crossings("back",lambda a,b:a<4.45<=b)
            closed = crossings("back",lambda a,b:a>.05>=b)
            assert len(begin)==len(opened)==len(closed)==1,(name,begin,opened,closed)
            diff = (np.array([.1667,.375])+begin[0]-[opened[0],closed[0]])*1000
            print(name,"pump ms",diff.round(1))
            assert max(abs(diff))<=50
assert not failed, failed
print("PASS reload contacts, both shoulders")

