"""Generate a candidate in output. The coordinator decides which revision to promote."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())


def main():
    out = Path(tempfile.mkdtemp(prefix='porto-shore-',dir=ROOT/'output'))
    print(out,flush=True)
    env = dict(os.environ,PORTO_SHORE_RUN=str(out),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for name in ('build_rim.py','measure.py','pack.py','paper_points.py'):
        subprocess.run([sys.executable,'-B',str(HERE/'Build'/name)],cwd=ROOT,env=env,check=True)
    for name in ('coast_rim.bin.gz','T_ShoreRim.png','banks.json','paper_ii.json','shorelines.json'):
        data = (out/name).read_bytes()
        print(name,hashlib.sha256(data).hexdigest(),
              'matches' if data==(HERE/name).read_bytes() else 'changed')
    print('Check the new survey, street and pier contacts before promoting any changes.')


if __name__=='__main__':
    main()
