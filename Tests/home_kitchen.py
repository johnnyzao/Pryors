"""Run from the root via python -B Tools/RunTest.py -n 1 -- python -B Tests/home_kitchen.py 0 1 2 3 4 5"""
import os,re,sys,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageChops
from pryors_editor import ROOT
dest=ROOT/'output/home-equipment/unreal'
dest.mkdir(exist_ok=True,parents=True)
from pryors_editor import launch_game
(dest.parent/'rooms').mkdir(exist_ok=True)
failed=[]
for h in map(int,sys.argv[1:] or range(6)):
    run=Path(tempfile.mkdtemp(prefix=f'layout{h}-',dir=dest))
    user=run/'user'
    f=user/'Saved/SaveGames/Base-v1.txt'
    f.parent.mkdir(parents=True)
    f.write_text(f'120000,3,0,2,0,0,0,0,0,0,0,{min(5,h+1)},0,0,,,,,1')
    engine=Path(os.environ.get('UE_ROOT','E:/EpicGames/UE_5.9'))
    log=run/'run.log'
    print('KITCHEN RUN',run,flush=True)
    job=launch_game([str(engine/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'),str(ROOT/'Pryors.uproject'),
        '/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode','-game','-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoSteam','-NoAnalytics','-NoSaveConfig','-NoAssetRegistryCacheWrite','-multiprocess','-RenderOffscreen','-windowed','-ResX=1440','-ResY=900','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-KitchenTest','-SecondsToRun=45',f'-ini:GameUserSettings:[Pryors.MatchSettings]:Home={h}',f'-UserDir={user}',f'-abslog={log}'],cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW)
    try:job.wait(timeout=200)
    except subprocess.TimeoutExpired:job.kill();job.wait()
    report=log.read_text(encoding='utf8',errors='replace')
    print(job.pryors_module,job.returncode,flush=True)
    print('\n'.join(re.findall('(?:HOME_KITCHEN|KITCHEN_TEST|Ensure condition failed|Fatal error|Failed to compile Material|Default Material will be used).*',report))[:2200],flush=True)
    ok=not job.returncode and f'KITCHEN_TEST RESULT PASS layout={h}' in report and not re.search('Ensure condition failed|Fatal error',report)
    for i in range(3):
        pair=[dest/f'house{h}-{i}-{state}.png' for state in ['closed','open']]
        if not all(p.is_file() and p.stat().st_mtime>=f.stat().st_ctime for p in pair):
            ok=False;continue
        a,c=[Image.open(p).convert('RGB') for p in pair]
        delta=ImageChops.difference(a,c).convert('L')
        changed=sum(delta.histogram()[12:]);print(i,a.size,changed,flush=True)
        if changed<400:ok=False
    if h==1:
        ok=ok and 'KITCHEN_DRESSING loaded=1' in report and 'KITCHEN_WINDOW pieces=4 remaining=0' in report and 'KITCHEN_JOINT aligned=1 gap=1.0' in report and 'KITCHEN_REVEAL glass=1 wall=1' in report
        print(re.findall('KITCHEN_(?:WINDOW|JOINT|REVEAL).*',report),flush=True)
        for name in ('closed','open','worktop','table','front','exterior','dinner','meter','floor','pot'):
            shot=dest.parent/'rooms'/f'Second-{name}.png'
            ok=ok and shot.is_file() and shot.stat().st_mtime>=f.stat().st_ctime
    if h in (2,5):
        house='Third' if h==2 else 'Brick'
        for name in ('room','fridge'):
            shot=dest.parent/'rooms'/f'{house}-{name}.png'
            ok=ok and shot.is_file() and shot.stat().st_mtime>=f.stat().st_ctime
    if not ok:failed.append(h)
if failed:raise SystemExit('Inspect '+str(failed))
