"""Development only. Queue one game with RunTest.py -n 1, all coordinates in m."""
import argparse
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from pryors_editor import ROOT, run_game

ART = ROOT / 'Assets/Maps/PortoGaia'
sys.path.insert(0,str(ART/'Districts'))
import plan

ENGINE = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9')) / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
MAPS = {'trial':'Developers/PortoLandmarks/PortoGaia',
        'districts':'Developers/PortoDistricts/PortoGaia','main':'Pryors/Maps/PortoGaia'}


def interior_path(site,index):
    source={5:'StationHall',11:'LiteraryDetail/BookshopHall',22:'CasaDaMusica/Detail',23:'Stadium/Grand'}[site]
    data=json.loads((ART/source/'interior.json').read_bytes())
    if site==23:
        x,y,z,yaw=plan.STADIUM
        sx=sy=sz=1
    else:
        lot,sx,sy,sz,dx,dy=plan.SITES[site]
        x,y,yaw=plan.axes(lot)
        z=plan.LOTS[lot]['base']
        if site == 11:
            z += .07*sz
        u,v=plan.offset(yaw,dx,dy)
        x,y=x+u,y+v
        if site==22:
            x,y,z,yaw=plan.MUSIC
        if site in plan.MOVED:
            x,y,z,yaw=plan.MOVED[site]
            if site==11:
                z += .07*sz
    result=[]
    for ax,ay,az in data['routes'][index]:
        i,j=plan.offset(yaw,ax*sx,ay*sy)
        point=(x+i,y+j,z+az*sz)
        if result:
            prev=result[-1]
            count=math.ceil(math.dist(prev,point)/2.5)
            for step in range(1,count):
                result.append(tuple(a+(b-a)*step/count for a,b in zip(prev,point)))
        result.append(point)
    return result


def route(name):
    match=re.fullmatch(r'hall(05|11|22|23)-(\d+)',name)
    if match:
        return interior_path(*map(int,match.groups()))
    if name == 'stadium':
        return [(*plan.stadium_point(31.6*math.cos(i*math.tau/72),37.6*math.sin(i*math.tau/72)),45.05)
                for i in range(73)]
    if name == 'centre':
        corners=[(-7.84,-581.97),(8.73,-581.88),(23.4,-581.68),(25.,-566.)]
        points=[(*corners[0],45.)]
        for a,b in zip(corners,corners[1:]):
            n=math.ceil(math.dist(a,b)/2.5)
            for step in range(1,n+1):
                points.append((*(p+(q-p)*step/n for p,q in zip(a,b)),45.))
        return points
    if name == 'arrabida':
        walks=json.loads(gzip.decompress((ART/'Districts/morro_walk.json.gz').read_bytes()))['walks']
        track,=[w for w in walks if math.dist(w[0][:2],(-516.2754,256.8749))<.01]
        points=[track[0]]
        for p in track[1:-1]:
            if math.dist(p,points[-1]) >= (1.25 if 267<p[1]<276 else 2.):
                points.append(p)
        if math.dist(points[-1],track[-1])<1.1:
            points.pop()
        return [*points,track[-1]]
    if name in ('market','books','river'):
        site={'market':10,'books':11,'river':18}[name]
        lot,sx,sy,sz,dx,dy = plan.SITES[site]
        x,y,a=plan.axes(lot)
        if site in plan.MOVED:
            x,y,base,a=plan.MOVED[site]
            dx=dy=0.
        def local(u,w,z):
            i,j=plan.offset(a,dx+u*sx,dy+w*sy)
            return x+i,y+j,z
        if site == 10:
            return [local(0,12.-i*2,45) for i in range(13)]
        if site == 11:
            floor=base if site in plan.MOVED else plan.LOTS[lot]['base']
            return [local(-2.125,v,floor+.07*sz) for v in (13.,11.25,9.5,7.75,6.)]
        return [local(u,-2.2,8.1) for u in range(-15,16,2)]
    paths = json.loads(gzip.decompress((ART/'StreetLinks/paths.json.gz').read_bytes()))
    group = int(name.removeprefix('lane'))
    track, = [r['walk'] for r in paths if r['group']==group]
    points = [track[0]]
    for p in track[1:]:
        if math.dist(p,points[-1]) >= 2.:
            points.append(p)
    if math.dist(points[-1],track[-1])>1.3:
        points.append(track[-1])
    else:
        points[-1]=track[-1]
    return points


def visit(out,level,name):
    folder=out/name
    folder.mkdir()
    log = folder/'game.log'
    cmd=[str(ENGINE),str(ROOT/'Pryors.uproject'),'/Game/'+level,'-game','-unattended',
        '-nosplash','-nop4','-NoSound','-NoSteam','-NoLiveCoding','-NoAnalytics','-FullHouses',
        '-NoCrashDialog','-NoMCP','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite',
        '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-forcelogflush',
        f'-abslog={log}',f'-UserDir={folder}/player']
    if name == 'audit':
        cmd += ['-NullRHI','-CityAudit']
    else:
        cmd += ['-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ExecCmds=r.VSync 0,t.MaxFPS 0,ShowHUD']
        if name == 'entries':
            cmd += [f'-BayReview={folder}','-BayChart']
        else:
            points=route(name)
            path=folder/'route.txt'
            path.write_text(''.join(f'X={100*x:.3f} Y={100*y:.3f} Z={100*z:.3f}\n' for x,y,z in points))
            cmd += ['-UseFixedTimeStep','-FPS=30','-HeistPerf','-HeistBaseline',
                    f'-BayCrossing={path}',f'-BayShots={folder}']
    game=run_game(cmd,cwd=ROOT,timeout=500,stdout=subprocess.DEVNULL,
                  stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    data=log.read_text(errors='replace')
    errors = [l for l in data.splitlines() if re.search(
        r'(Failed to compile Material|missing usage flag|Default Material will be used|Fatal error|BAY_CROSS FAIL|CITY_AUDIT FAIL|BAY_CHECK \d+ FAIL)',l)]
    if name=='audit':
        passed=bool(re.search('CITY_AUDIT DONE .*failures=0',data))
    elif name=='entries':
        passed = ('BAY_CHECK' in data and not re.search(r'BAY_CHECK \d+ FAIL',data) and
            re.search('BAY_SIGHT .*errors=0',data) is not None and
            'BAY_GUARD close=1 held=1 resumed=1' in data and (folder/'bay.png').exists())
    else:
        passed = 'BAY_CROSS PASS drive=0' in data and data.count('BAY_CROSS drive=0 point=')==len(points)-1
    return dict(passed=bool(passed and game.returncode==0), errors=errors,
                points=data.count('BAY_CROSS drive=0 point='), entries=data.count('BAY_CHECK '),
                summary=[l for l in data.splitlines() if re.search('BAY_SIGHT|CITY_AUDIT DONE|BAY_GUARD',l)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map',choices=MAPS)
    parser.add_argument('scenes',nargs='+')
    opts=parser.parse_args()
    assert os.getenv('PRYORS_IN_QUEUE')
    out=Path(tempfile.mkdtemp(prefix='porto-visit-'+opts.map+'-',dir=ROOT/'output'))
    level=MAPS[opts.map]
    def revision():
        return hashlib.sha256((ROOT/'Content'/(level+'.umap')).read_bytes()).hexdigest()
    result=dict(map=revision(),runs={})
    print(out,flush=True)
    for name in opts.scenes:
        r=visit(out,level,name)
        assert revision()==result['map']
        result['runs'][name]=r
        (out/'results.json').write_text(json.dumps(result,indent=2))
        print(name,r['passed'],r['points'],r['entries'],str(r['summary'])[:420],flush=True)
    assert all(r['passed'] for r in result['runs'].values()),out


if __name__=='__main__':
    main()
