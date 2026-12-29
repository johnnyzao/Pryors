"""Development, one game at a time: python Tools/RunTest.py -n 1 -- Tests/porto22_views.py"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

from pryors_editor import launch_game

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.getenv('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
BASE = '/Game/Pryors/Maps/PortoGaia'
STAGE = '/Game/Developers/Porto22_PortoGaia'
VIEWS = {'street':(11,-24,1.15,10,112), 'stairs':(-3.9,-13,1.15,6,58),
         'hall':(14,-10,1.15,18,126)}
KEYS = ['FrameTime','GameThreadTime','RenderThreadTime','GPUTime','RHIThreadTime','RHI/DrawCalls','DrawCalls']

def pose(view):
    x,y,z,pitch,yaw = VIEWS[view]
    a = math.radians(-5.856)
    pos = (-27521.65+100*(x*math.cos(a)-y*math.sin(a)),
           -68294.15+100*(x*math.sin(a)+y*math.cos(a)),4500+100*z,pitch,yaw-5.856,0)
    return ' '.join(f'{v:.3f}' for v in pos)

def performance(folder):
    csv.field_size_limit(4000000)
    for path in folder.rglob('*.csv'):
        with path.open(encoding='utf-8-sig',errors='replace') as f:
            rows = [r for r in csv.reader(f) if r]
        if len(rows)<30:
            continue
        header = rows[-2] if 'FrameTime' in rows[-2] else rows[0]
        if 'FrameTime' not in header:
            continue
        result = {}
        for k in KEYS:
            if k not in header:
                continue
            j = header.index(k)
            values = sorted(float(r[j]) for r in rows[10:-5] if len(r)>j and r[j])
            if values:
                result[k] = {'n':len(values),'median':statistics.median(values),'p95':values[int(.95*len(values))]}
        return result
    raise RuntimeError(f'Missing CSV in {folder}')

def visit(out, name, level, view):
    folder = out/name
    folder.mkdir()
    log,cmd,frame = folder/'play.log',folder/'probe.cmd',folder/'probe.cmd.png'
    args = [str(ENGINE),str(ROOT/'Pryors.uproject'),level+'?Profile=0','-game','-RenderOffscreen',
            '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-ResX=1600','-ResY=900','-windowed',
            '-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP',
            '-NoCrashDialog','-NoSaveConfig','-NoAssetRegistryCacheWrite','-multiprocess','-forcelogflush',
            f'-abslog={log}',f'-UserDir={folder}/player',f'-PryorsBayProbe={cmd}',
            '-ExecCmds=r.VSync 0,t.MaxFPS 0,BugItGo '+pose(view)]
    if view=='street':
        args.append('-HeistPerf')
    def read():
        return log.read_text(errors='replace') if log.exists() else ''
    def send(s):
        tmp = cmd.with_suffix('.tmp')
        tmp.write_text(s)
        tmp.replace(cmd)
    def wait(check,timeout):
        until = time.monotonic()+timeout
        while not check():
            if proc.poll() is not None or time.monotonic()>until:
                raise RuntimeError(f'No response from {log}')
            time.sleep(.5)
    print(name,level,pose(view),flush=True)
    with launch_game(args,cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW,
                     stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT) as proc:
        try:
            fingerprint = hashlib.sha256(proc.pryors_module.read_bytes()).hexdigest()
            wait(lambda:'BAY_STATE' in read() and 'BugItGo to:' in read(),420)
            time.sleep(8)
            if view=='street':
                send('perf start')
                wait(lambda:'HEIST_PERF phase=start' in read(),40)
                time.sleep(10)
                send('perf stop')
                wait(lambda:'HEIST_PERF phase=stop' in read(),40)
                time.sleep(1)
            send('shot '+name)
            wait(lambda:frame.exists() and frame.stat().st_size>5000,90)
            time.sleep(1)
            frame.replace(out/(name+'.png'))
            if view=='street':
                wait(lambda:'CSV finalize time' in read() or any(folder.rglob('*.csv')),220)
                time.sleep(2)
            send('quit now')
            proc.wait(timeout=120)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=60)
    data = read()
    warnings = [s for s in data.splitlines() if any(token in s for token in
                ('Failed to compile Material','Default Material will be used','missing usage flag'))]
    assert not any('CasaDaMusica' in s for s in warnings),warnings
    assert level in data
    return dict(level=level,pose=pose(view),module=fingerprint,diagnostics=warnings,
                metrics=performance(folder) if view=='street' else {})

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--level',default=STAGE)
    parser.add_argument('--only',choices=['before',*VIEWS])
    args = parser.parse_args()
    assert os.getenv('PRYORS_IN_QUEUE')
    out = Path(tempfile.mkdtemp(prefix='porto22-views-',dir=ROOT/'output'))
    print(out,flush=True)
    results = {}
    for key in ['before',*VIEWS]:
        if args.only and args.only!=key:
            continue
        level = BASE if key=='before' else args.level
        path = ROOT/'Content'/(level.removeprefix('/Game/')+'.umap')
        deadline = time.monotonic()+240
        while level==STAGE and time.monotonic()<deadline:
            if path.exists() and time.time()-path.stat().st_mtime>5 and b'Porto22_CasaDaMusica' in path.read_bytes():
                break
            time.sleep(2)
        blob = path.read_bytes()
        contains_hall = b'SM_CasaDaMusica' in blob and b'Porto22_CasaDaMusica' in blob
        if key == 'before' and contains_hall:
            print('Baseline unavailable: Porto 22 already present',flush=True)
            continue
        assert contains_hall == (key!='before'), (level,key)
        map_hash = hashlib.sha256(blob).hexdigest()
        del blob
        results[key] = visit(out,key,level,'street' if key=='before' else key)
        results[key]['map_sha256'] = map_hash
        results[key]['map_stable'] = hashlib.sha256(path.read_bytes()).hexdigest()==map_hash
        (out/'results.json').write_text(json.dumps(results,indent=2))
        print(key,results[key]['metrics'],flush=True)
    assert results and len({r['module'] for r in results.values()})==1
    assert all(r['map_stable'] for r in results.values())
    assert args.only or 'before' in results, 'Missing baseline'
    print('PORTO22 VIEWS PASS',out,flush=True)

if __name__=='__main__':
    main()
