"""Reproduce the asset with Blender, VibeTextureDesigner and the PRYORS tools, from any path in the tree."""
import os,sys,subprocess,json
from pathlib import Path
D=Path(__file__).resolve().parent
PROJECT=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
S=PROJECT/'.agents/skills'
VTD=Path(os.environ['VTD_HOME']).resolve()
py=[sys.executable,'-B']
base=['blender','-b','--factory-startup','-t','3','--python-exit-code','1']
def run(job,cmd):
    with open(D/(job+'.log'),'w',encoding='utf-8') as f:
        p=subprocess.run(cmd,cwd=D,stdout=f,stderr=subprocess.STDOUT)
    print(job,p.returncode,(D/(job+'.log')).read_text(encoding='utf8',errors='replace')[-550:],flush=True)
    p.check_returncode()
if 'prepare' in sys.argv:
    run('construction',base+['-P',D/'build.py','--','neutral'])
    run('bake',base+['-P',VTD/'tools/blender/bake_mesh_maps.py','--','--mesh',D/'neutral.glb','--out',D/'maps','--size','512','--cpu','--samples','5','--curvature-distance','0.0007','--ao-distance','0.004'])
    run('panel',base+['-P',D/'panel.py'])
if 'build' in sys.argv:
    run('textures',py+[D/'textures.py'])
    run('build',base+['-P',D/'build.py'])
    run('export',base+[D/'HouseCamera.blend','-P',S/'pryors-decor/scripts/export_prop.py'])
if 'check' in sys.argv:
    glbs=sorted(D.glob('SM_HouseCamera_LOD*.glb'))
    run('geometry',py+[S/'pryors-decor/scripts/check_prop.py',D])
    for name in ['verify','validate-materials','detail']:
        run(name,py+[S/f'pryors-3d-assets/scripts/{name}.py',*glbs])
if 'render' in sys.argv:
    run('render',base+[D/'HouseCamera.blend','-P',D/'render.py'])
