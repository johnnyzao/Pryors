"""Run via Tools/RunTest.py -n 1 from the repository root."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, time
from PIL import Image

assert os.environ.get("PRYORS_IN_QUEUE") == "1"
here = Path(__file__).resolve().parent
root = Path.cwd()
lab = here / str(int(time.time()))
lab.mkdir()
family = Path("Content/Pryors/Equipment/Weapons")
sources = Path("Assets/Equipment/Weapons")
ids = "AWX DesertHawk G200 GR12 KA47 LB6 MK4A MX7 PX9S R38 R880 T45 VX9".split()
engine = Path(os.environ.get("UE_ROOT","E:/EpicGames/UE_5.9"))/"Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
project = lab/"Finish.uproject"
project.write_text(json.dumps(dict(FileVersion=3, EngineAssociation="5.9", Plugins=[
    dict(Name=name, Enabled=True) for name in ("PythonScriptPlugin","EditorScriptingUtilities")])))
print(lab, flush=True)

def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dependency(rel):
    copy(root/family/rel, lab/family/rel)

dependency("M_TideFinish.uasset")
for channel in ("BaseColor","RM"):
    dependency(f"MK4A/T_MK4A_{channel}.uasset")
hashes = {}
for key in ids:
    dependency(f"{key}/T_{key}_Normal.uasset")
    revision = here.parent/"revision"/f"{key}.json"
    expected = json.loads(revision.read_text()) if revision.exists() else json.loads((here/"approved.json").read_text())[key]
    hashes[key] = expected
    base = root/sources/key/"Base"
    if (base/key).exists():
        base /= key
    for channel in ("BaseColor","ORM","Normal","NormalDX"):
        name = f"T_{key}_{channel}.png"
        src = root/"output/weapon-skins/pryors-bundle"/key/"textures"/name
        normal = channel.startswith("Normal")
        if not src.exists() and not revision.exists():
            src = base/"textures"/name if normal else root/sources/key/"Skins/Pryors"/name
        assert sha(src) == expected[name], src
        with Image.open(src) as image:
            assert image.size == (2048,2048)
            image.verify()
        if normal:
            assert sha(base/"textures"/name) == expected[name]
        else:
            copy(src, lab/sources/key/"Skins/Pryors"/name)
(lab/"approved.json").write_text(json.dumps(hashes,indent=2))
for phase in ("import","verify"):
    log = lab/f"{phase}.log"
    args = [str(engine),str(project),"-run=pythonscript","-script="+(here/"finish.py").as_posix(),
            "-NullRHI","-unattended","-nosplash","-nop4","-NoSound","-NoLiveCoding","-NoAnalytics",
            "-Multiprocess","-abslog="+str(log)]
    with (lab/f"{phase}.txt").open("wb") as stream:
        result = subprocess.run(args,env=dict(os.environ,FINISH_PHASE=phase,FINISH_ROOT=str(lab)),
            stdout=stream,stderr=subprocess.STDOUT,timeout=600,creationflags=subprocess.CREATE_NO_WINDOW)
    data = log.read_text(encoding="utf-8",errors="replace")
    assert result.returncode == 0 and f"PASS {phase} 13" in data, log
    print("PASS",phase,flush=True)
files = list((lab/family).glob("*/Skins/Pryors/*.uasset"))+[lab/family/"M_PryorsFinish.uasset"]
assert len(files)==40
for file in files:
    assert b"/Game/New" not in file.read_bytes()
    copy(file,here/"delivery"/file.relative_to(lab))
for file in (lab/sources).rglob("*.png"):
    copy(file,here/"delivery"/file.relative_to(lab))
copy(lab/"approved.json",here/"approved.json")
copy(lab/"verified.json",here/"verified.json")
print("PASS 40 packages and 26 PNGs")
