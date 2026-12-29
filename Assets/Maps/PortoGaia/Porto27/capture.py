"""Run through Tools/RunTest.py -n 1 against the root Development module."""
import hashlib, json, os, re, time, subprocess, tempfile
from pathlib import Path
assert os.environ.get('PRYORS_IN_QUEUE')
root=Path(__file__).resolve().parents[4]
copy=root
folder=Path(tempfile.mkdtemp(prefix='porto27-game-',dir=root/'output'))
print(folder,flush=True)
log=folder/'game.log'
probe=folder/'tavern.cmd'
image=folder/'tavern.cmd.png'
level='/Game/Pryors/Maps/PortoGaia' if os.getenv('PORTO27_COMBINED')=='1' else '/Game/Pryors/Maps/Porto27/PortoGaia'
assert (root/'Content'/(level.removeprefix('/Game/')+'.umap')).is_file()
args=['E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(copy/'Pryors.uproject'),level,
      '-game','-RenderOffscreen','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-ResX=1280','-ResY=720',
      '-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoSteam','-NoMCP','-NoCrashDialog',
      '-NoSaveConfig','-multiprocess','-forcelogflush','-abslog='+str(log),'-UserDir='+str(folder),
      '-ExecCmds=t.MaxFPS 0,BugItGo -28524 -55419 4600 0 88.136 0,Walk','-csvCaptureFrames=480','-PryorsBayProbe='+str(probe)]
(folder/'args.txt').write_text(subprocess.list2cmdline(args))
manifest=copy/'Binaries/Win64/UnrealEditor.modules'
module=json.loads(manifest.read_text(encoding='utf-8-sig'))['Modules']['Pryors']
assert re.fullmatch(r'UnrealEditor-Pryors(-[0-9]+)?\.dll',module)
dll=copy/'Binaries/Win64'/module
expected='5AC4BA6281485F16044A1E0C000A304AAD34BC761DBCEC46F623308C9D28C69D'
digest=hashlib.sha256(dll.read_bytes()).hexdigest().upper()
if digest!=expected: print('Different Development module. Timing is not directly comparable.',flush=True)
print(dll,digest,flush=True)
with subprocess.Popen(args,cwd=copy,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT) as proc:
    def wait(test,timeout):
        stop=time.monotonic()+timeout
        while not test():
            if proc.poll() is not None or time.monotonic()>stop:
                raise RuntimeError(f'Timeout or game exit. See {log}')
            time.sleep(.25)
    def shoot(label):
        probe.write_text('shot '+label)
        wait(lambda:image.is_file() and image.stat().st_size>10000,65)
        time.sleep(.65)
        image.rename(folder/(label+'.png'))
        print('Captured',label,flush=True)
    try:
        wait(lambda:log.exists() and 'csv finalize time' in log.read_text(errors='ignore').lower(),410)
        shoot('street')
        for name,seconds in [('porch',1.80),('door',1.45),('threshold',1.10),('room',1.24),('counter',1.33),('bar',.85)]:
            probe.write_text('walk on')
            time.sleep(seconds)
            probe.write_text('walk off')
            time.sleep(1.7)
            shoot(name)
        probe.write_text('quit now')
        assert proc.wait(timeout=100)==0
    finally:
        if proc.poll() is None: proc.terminate()
for row in log.read_text(errors='replace').splitlines():
    if any(t in row.lower() for t in ('failed to compile material','default material will be used','missing usage flag','error:')):
        print(row)




