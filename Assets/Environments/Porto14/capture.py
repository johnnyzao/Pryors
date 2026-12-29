"""Native Development captures. Use python Tools/RunTest.py -n 1 -- Assets/Environments/Porto14/capture.py."""
import os,sys,math,json,tempfile,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Tests'))
import porto23_views as h
LEVEL='/Game/Pryors/Maps/Porto14/PortoGaia'
VIEWS={'near':(-1950,925,125,23,-36),'far':(-2880,2080,135,15,-37),'tile':(-840,1070,130,14,-91)}
def pose(view):
    x,y,z,p,yaw=VIEWS[view]
    a=math.radians(78)
    return ' '.join(f'{v:.3f}' for v in (25359.73+x*math.cos(a)-y*math.sin(a),-66860.32+x*math.sin(a)+y*math.cos(a),4500+z,p,78+yaw,0))
if __name__=='__main__':
    assert os.getenv('PRYORS_IN_QUEUE')
    out=Path(tempfile.mkdtemp(prefix='porto14-views-',dir=ROOT/'output'))
    print(out,flush=True)
    os.environ['PRYORS_QA_DIR']=str(out)
    results={}
    if 'far' in sys.argv or len(sys.argv)==1:
        baseline=ROOT/'Content/Pryors/Maps/PortoGaia.umap'
        before=hashlib.sha256(baseline.read_bytes()).hexdigest()
        h.pose=lambda view:pose('far')
        try:
            row=h.visit(out,'before','/Game/Pryors/Maps/PortoGaia','street')
            results['before']=dict(row,map_sha256=before,map_stable=hashlib.sha256(baseline.read_bytes()).hexdigest()==before)
        except Exception as exc:
            results['before']={'error':str(exc)}
        (out/'results.json').write_text(json.dumps(results,indent=2))
    path=ROOT/'Content/Pryors/Maps/Porto14/PortoGaia.umap'
    deadline=time.monotonic()+300
    while not (path.exists() and b'SM_Chapel' in path.read_bytes()):
        assert time.monotonic()<deadline,'Missing isolated stage'
        time.sleep(3)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    for key in sys.argv[1:] or VIEWS:
        h.pose=lambda view:pose(key)
        try:
            row=h.visit(out,key,LEVEL,'street' if key=='far' else key)
            assert not any('Porto14' in s for s in row['diagnostics'])
            assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
            results[key]=dict(row,map_sha256=digest)
        except Exception as exc:
            results[key]={'error':str(exc)}
        (out/'results.json').write_text(json.dumps(results,indent=2))
        print(key,results[key],flush=True)
    assert all('error' not in row for row in results.values())
