"""Queue with Tools/RunTest.py -n 1. Save only after a successful rehearsal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from pryors_editor import run_game

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / 'Content/Pryors/Maps/PortoGaia.umap'
ENGINE = Path(os.environ.get('UE_ROOT', 'E:/EpicGames/UE_5.9')) / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('assets','trial','apply','check','core'))
    parser.add_argument('--report',type=Path)
    opt = parser.parse_args()
    assert os.getenv('PRYORS_IN_QUEUE')
    out = Path(tempfile.mkdtemp(prefix='porto-landmarks-'+opt.action+'-', dir=ROOT/'output'))
    print(out,flush=True)
    env = dict(os.environ,PORTO_ACTION=opt.action,PORTO_REPORT=str(out))
    if opt.action=='apply':
        trial=json.loads(opt.report.read_bytes())
        assert trial['mode']=='trial' and trial['verified']
        assert trial['baseline']==hashlib.sha256(MAP.read_bytes()).hexdigest()
        env['PORTO_TRIAL']=str(opt.report.resolve())
    script = ROOT / 'Tools/porto_landmarks.py'
    cmd = [str(ENGINE),str(ROOT/'Pryors.uproject'),f'-ExecutePythonScript={script}',
           '-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-NoMCP',
           '-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite','-forcelogflush',
           '-NoCrashDialog',f'-abslog={out}/editor.log',f'-UserDir={out}/profile']
    if opt.action=='assets':
        cmd += ['-RenderOffscreen','-AllowCommandletRendering','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384']
    else:
        cmd.append('-NullRHI')
    result=run_game(cmd,env=env,cwd=ROOT,timeout=1400,creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    log=(out/'editor.log').read_text(errors='replace')
    if result.returncode or 'LANDMARKS PASS' not in log:
        print('\n'.join(line for line in log.splitlines() if 'Error:' in line or 'LANDMARK' in line)[-3200:])
        raise RuntimeError(f'Check {out}/editor.log')
    report=json.loads((out/'report.json').read_bytes())
    print('PASS',opt.action,report['final'],out,flush=True)


if __name__=='__main__':
    main()
