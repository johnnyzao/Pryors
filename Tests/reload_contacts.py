"""Run via python Tools/RunTest.py -n 1 -- Tests/reload_contacts.py output/<run>."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import numpy as np
import soundfile as sf
from pryors_editor import run_game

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
bank = root/"Assets/Shared/Audio/ReloadContacts"
def peaks(name, gap=.03):
    x, rate = sf.read(bank/(name+".wav"))
    on = np.flatnonzero(x)
    return np.array([a[np.argmax(abs(x[a]))]/rate for a in np.split(on,np.flatnonzero(np.diff(on)>gap*rate)+1)])

cases = re.split(r"SHELL_CASE (\w+) ammo=\d+ wanted=\d+ ok=1", log)
assert len(cases)==49, cases[1::2]
models = {"mk4":("MK4A",0,1.32),"ka47":("KA47",4,1.32),"px9":("PX9S",1,1.05),"mx7":("MX7",5,1.32),
          "t45":("T45",10,1.32),"lb6":("LB6",11,1.32),"g200":("G200",12,1.32)}
for data, name in zip(cases[::2],cases[1::2]):
    key = name.removesuffix("_l")
    starts = re.findall(r"RELOAD_WAVE name=(\w+) local=1 time=([.\d]+) until=([.\d]+) offset=([-.\d]+)",data)
    if key in models:
        model, design, duration = models[key]
        assert len(starts)==1 and starts[0][0]=="Reload_"+model, (name,starts)
        _, time, until, offset = starts[0]
        zero = float(time)-float(until)+duration-float(offset)
        rows = re.findall(rf"RELOAD_POSE design={design} phase=([.\d]+) dropped=(\d) hidden=(\d) z=([-\d.]+)",data)
        release = next(float(t) for t,d,h,z in rows if d=="1" and h=="1")
        seat = next(float(t) for t,d,h,z in rows if float(t)>.6 and h=="0" and float(z)>=(-.02 if design in (0,5,10,11,12) else 1.08))
        delta = (peaks(starts[0][0])+zero-np.array([release,seat])*duration)*1000
        print(name, "release / seat ms",delta.round(1))
        assert np.max(abs(delta))<35, (name,delta)
    if key=="r38":
        assert [x[0] for x in starts]==["Reload_R38"], (name,starts)
        _, clock, until, offset = starts[0]
        rows = [{k:float(v) for k,v in re.findall(r"(now|deg|rounds|seat|air)=([-.\d]+)",line)} for line in re.findall(r"CYLINDER who=\S+ local=1 (.*)",data)]
        drawn = [next(r["now"] for r in rows if r["deg"]>=84.9), next(r["now"] for r in rows if r["air"]>=3),
                 next(r["now"] for a,r in zip(rows,rows[1:]) if r["rounds"] and a["seat"]-r["seat"]<.02 and r["seat"]<1.),
                 next(r["now"] for a,r in zip(rows,rows[1:]) if a["deg"]>0 and r["deg"]<=0)]
        audio = peaks("Reload_R38", .01)
        assert len(audio)==4, audio
        delta = (audio+float(clock)-float(offset)-drawn)*1000
        print(name,"open / cases / rounds / shut ms",delta.round(1))
        assert np.max(abs(delta))<35, (name,delta)
    if key=="bolt":
        assert [x[0] for x in starts]==["Reload_AWX"], starts
        _, clock, until, offset = starts[0]
        original, rate = sf.read(root/"Assets/Equipment/Weapons/AWX/Audio/Approved/AWX_Reload.wav", dtype="int16")
        timed, hz = sf.read(bank/"Reload_AWX.wav", dtype="int16")
        assert rate == hz == 48000 and np.array_equal(original[original!=0], timed[timed!=0])
        audio = peaks("Reload_AWX")
        assert len(audio)==4
        audio += float(clock)-float(until)+2.8-float(offset)
        frames = [dict(re.findall(r"(\w+)=([^ ]+)",line)) for line in re.findall(rf"SHELL_FRAME {name} (.*)",data)]
        drawn = [next(float(r["t"]) for r in frames if float(r["t"])>0 and float(r["phase"])>=t) for t in (.24,.70,.875,.96)]
        delta = 1000*(audio-drawn)
        print(name,"AWX release / seat / pull / close ms",np.round(delta,1))
        assert np.max(abs(delta)) < 35, delta
    if key in ("one","six","shots"):
        expected = {"one":["Reload_R880"],"six":["Reload_R880_Empty"]+["Reload_R880"]*5,"shots":[]}[key]
        assert [x[0] for x in starts]==expected,(name,starts)
        rows = [dict(re.findall(r"(\w+)=([^ ]+)",line)) for line in re.findall(rf"SHELL_FRAME {name} (.*)",data)]
        for i,(wave,clock,until,offset) in enumerate(starts):
            contact = peaks(wave)[-2:] + float(clock)-float(until)+.55-float(offset)
            cycle = [r for r in rows if int(r["on"]) and i*.55+.01 < float(r["t"]) <= (i+1)*.55+.01]
            drawn = [next(float(r["t"])-i*.55 for r in cycle if float(r["phase"])>=phase and int(r["drawn"])==2)
                     for phase in (.74,.92)]
            error = (contact-drawn)*1000
            print(name,i+1,"gate / catch ms",error.round(1))
            assert max(abs(error))<35, (name,contact,drawn)
        if key!="one":
            def crossings(field, test):
                return [float(b["t"]) for a,b in zip(rows,rows[1:]) if test(float(a[field]),float(b[field]))]
            begin = crossings("sound",lambda a,b:b and a!=b)
            opened = crossings("back",lambda a,b:a<4.45<=b)
            closed = crossings("back",lambda a,b:a>.05>=b)
            assert len(begin)==len(opened)==len(closed)==1,(name,begin,opened,closed)
            diff = (peaks("Reload_R880_Pump")+begin[0]-[opened[0],closed[0]])*1000
            print(name,"pump ms",diff.round(1))
            assert max(abs(diff))<=50
print("PASS reload contacts, both shoulders")

