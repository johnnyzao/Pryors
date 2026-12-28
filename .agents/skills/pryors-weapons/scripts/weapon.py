"""One weapon from start to import. python .agents/skills/pryors-weapons/scripts/weapon.py <step> <W> [args]

  start  <W> <+x|-x>   output/weapon-base/<W>/ with the HD read, the isolated Unreal project and copies of the assets of the game
  old    <W>           reads those assets, and dumps the mesh the game draws today for the comparisons
  photos <W>           photographs old and new in the isolated project, with the renderer of the game
  import <W>           imports the clean base in the isolated project and reads it back. The game is not touched
  place  <W>           copies the result to Content/. Only after the player approved the look, with no game open

Unreal goes through the shared queue of Tools/RunTest.py. Never opens the game."""
import hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ENGINE = Path('E:/EpicGames/UE_5.9/Engine/Binaries/Win64')
step, W = sys.argv[1:3]
TURN = ROOT / 'output/weapon-base/TURN'
if step != 'place' and TURN.exists() and TURN.read_text().strip() != W and 'WEAPON_OUT_ROOT' not in os.environ:
    sys.exit(f'NOT YOUR TURN: only {TURN.read_text().strip()} works now. Stop here and wait for the message of the main session.')
O = Path(os.environ.get('WEAPON_OUT_ROOT', ROOT / 'output/weapon-base')) / W
LAB, GAME = O / 'unreal', ROOT / 'Content/Pryors/Equipment/Weapons' / W
COPY = LAB / 'Content/Pryors/Equipment/Weapons' / W
OFF = '-RenderOffscreen -dx11 -sm5 -unattended -nosplash -nop4 -NoSound'.split()


def unreal(script, log, exe='UnrealEditor-Cmd.exe', how='-ExecutePythonScript=', **env):
    e = dict(os.environ, WEAPON=W, WEAPON_SRC=O.as_posix(), **env)
    log = O / 'src' / log
    r = subprocess.run([sys.executable, str(ROOT / 'Tools/RunTest.py'), '-n', '1', '--', str(ENGINE / exe), str(LAB / 'WeaponLab.uproject'),
                        how + (HERE / script).as_posix(), *OFF, '-NoLiveCoding', '-NoAnalytics', '-ModelContextProtocolPort=18977', f'-abslog={log}'],
                       cwd=ROOT, env=e, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT).returncode
    text = log.read_text('utf-8', 'replace') if log.is_file() else ''
    for line in text.splitlines():
        if re.search(r'WEAPON_|LAB |Traceback|LogPython: Error|Error: Assert', line): print(re.sub(r'^(\[[^\]]*\])+', '', line)[:420])
    print(script, 'exit', r)
    return text


def start(way):
    hd = ROOT / f'Assets/Equipment/Weapons/{W}/HD/{W}.blend'
    assert hd.is_file() and GAME.is_dir(), hd
    assert not (O / 'uv.json').exists(), f'{O} already holds a weapon'
    for p in (O / 'src', O / 'img', O / 'show', COPY, LAB / 'Config'): p.mkdir(parents=True, exist_ok=True)
    (LAB / 'WeaponLab.uproject').write_text(json.dumps(dict(FileVersion=3, EngineAssociation='5.9', Plugins=[
        dict(Name=n, Enabled=True) for n in ('PythonScriptPlugin', 'EditorScriptingUtilities', 'ProceduralMeshComponent')])))
    (LAB / 'Config/DefaultEngine.ini').write_text('[/Script/Engine.RendererSettings]\nr.DynamicGlobalIlluminationMethod=0\nr.ReflectionMethod=2\nr.Shadow.Virtual.Enable=0\n')
    for f in GAME.glob('*.uasset'): shutil.copy2(f, COPY)
    print('ASSETS', sorted(f.stem for f in GAME.glob('*.uasset')))
    subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'prepare.py'), '--', str(hd), str(O), way], check=True)


def old():
    unreal('read_weapon.py', 'read_old.log')
    stems = sorted(f.stem for f in COPY.glob('SM_*.uasset'))
    unreal('dump_game.py', 'dump_old.log', WEAPON_OUT=(O / 'src').as_posix(),
           WEAPON_MESHES=','.join(f'Game/Pryors/Equipment/Weapons/{W}/{s}' for s in stems))


def photos():
    unreal('unreal_lab.py', 'lab.log', 'UnrealEditor.exe', '-ExecCmds=py ', LAB=O.as_posix(), NAME=W, WAIT=os.environ.get('WAIT', '30'),
           BIAS=os.environ.get('BIAS', '-1.2'), OLD=f'Game/Pryors/Equipment/Weapons/{W}/SM_{W}')


def bring_in():
    old_ones = {f.stem for f in GAME.glob('SM_*.uasset')}
    new_ones = {f'SM_{W}{s}' for s in json.loads((O / 'uv.json').read_text())['assets']}
    assert old_ones == new_ones, f'the game has {sorted(old_ones)}, the clean base makes {sorted(new_ones)}'
    for f in GAME.glob('*.uasset'): shutil.copy2(f, COPY)
    for f in COPY.glob('SM_*.uasset'): f.unlink()
    good = 'WEAPON_BASE PASS' in unreal('import_weapon.py', 'import.log')
    if good: unreal('read_weapon.py', 'read_new.log')
    (O / 'imported.json').write_text(json.dumps({f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in COPY.glob('*.uasset')} if good else {}))
    print('IMPORT', 'PASS' if good else 'FAILED')
    sys.exit(not good)


def place():
    want = json.loads((O / 'imported.json').read_text())
    assert want, 'run import first'
    tasks = subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'UnrealEditor*' -or $_.Name -like 'Pryors*' } | ForEach-Object { $_.CommandLine }"],
                           capture_output=True, text=True, check=True).stdout
    assert 'Pryors.uproject' not in tasks, 'the game or the editor has the project open: wait until it closes, never close it'
    rel = GAME.relative_to(ROOT).as_posix()
    if subprocess.run(['git', 'status', '--porcelain', '--', rel], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        keep = O / 'backup'
        assert not keep.exists(), f'{keep} already exists: look at it before replacing a weapon that is not in git'
        shutil.copytree(GAME, keep); print('KEPT the present files in', keep)
    changed = [n for n, h in want.items() if hashlib.md5((GAME / n).read_bytes()).hexdigest() != h]
    for n in changed: shutil.copy2(COPY / n, GAME / n)
    bad = [n for n, h in want.items() if hashlib.md5((GAME / n).read_bytes()).hexdigest() != h]
    print('PLACED', sorted(changed), 'WRONG' if bad else 'all files equal', bad)
    sys.exit(bool(bad))


dict(start=lambda: start(sys.argv[3]), old=old, photos=photos, place=place, **{'import': bring_in})[step]()
