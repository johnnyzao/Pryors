"""Run through Tools/RunTest.py. Default to an isolated map."""
import argparse
import json
import sys
import os
from pathlib import Path
import subprocess
import tempfile

from pryors_editor import run_game

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('ids')
parser.add_argument('--apply-trial')
parser.add_argument('--sha256')
parser.add_argument('--promote-verified', metavar='EXPECTED_SHA256')
args = parser.parse_args()
assert os.getenv('PRYORS_IN_QUEUE')
folder = root/'output/porto-central'
folder.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, PORTO_BATCH_IDS=args.ids)
env.pop('PORTO_BATCH_SAVE', None)
env.pop('PORTO_BATCH_EXTRA', None)
if args.apply_trial:
    out = (folder/args.apply_trial).resolve()
    assert out.parent == folder.resolve() and args.sha256 and (out/'trial.json').exists()
    env['PORTO_BATCH_SAVE'] = args.sha256
    phase = 'shared'
else:
    out = Path(tempfile.mkdtemp(dir=folder, prefix='batch-'))
    phase = 'trial'
    if (folder/'next.txt').exists():
        env['PORTO_BATCH_EXTRA'] = (folder/'next.txt').read_text(encoding='ascii').strip()
env['PORTO_BATCH_OUT'] = str(out)
log = out/(phase+'.log')
print(log, flush=True)
engine = Path(os.getenv('UE_ROOT','E:/EpicGames/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
cmd = [str(engine),str(root/'Pryors.uproject'),f'-ExecutePythonScript={root}/Tools/porto_combined.py',
       '-NullRHI','-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics',
       '-NoMCP','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite',
       f'-abslog={log}',f'-UserDir={out}/{phase}Profile']
if not args.apply_trial and {16,32}.intersection(map(int,args.ids.split(','))):
    cmd.remove('-NullRHI')
    cmd.extend(['-RenderOffscreen','-AllowCommandletRendering'])
run_game(cmd, env=env, cwd=root, timeout=1500, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
         stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
report = out/(phase+'.json')
print(report.read_text())
assert 'CENTRAL FINISHED' in log.read_text(errors='replace')
if args.promote_verified:
    data = json.loads(report.read_text())
    assert not args.apply_trial and data['baseline'] == data['final']
    assert data['baseline'][1] == args.promote_verified and data['passed']
    ids = ','.join(map(str, data['passed']))
    subprocess.run([sys.executable, '-B', __file__, ids, '--apply-trial', out.name,
                    '--sha256', args.promote_verified], check=True)
