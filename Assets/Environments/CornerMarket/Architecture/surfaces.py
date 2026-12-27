"""Adapt the local VTD ceramic, floor and canvas recipes at their physical pitch."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent.resolve()
ROOT = HERE.parents[3]
DOCK = ROOT/'Assets/Shared/Materials/Dock07'
TOWN = ROOT/'Assets/Environments/Shared/Town'
DEST = HERE/'maps'
DEST.mkdir(exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument('library', type=Path, help='Local VTD retail library, maps folder')
args = parser.parse_args()
inventory = {}

def load(path):
    inventory[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return np.asarray(Image.open(path).convert('RGB'),dtype='f')

def write(name,data):
    Image.fromarray(np.uint8(np.clip(data,0,255))).save(DEST/(name+'.png'), compress_level=4)

for key,source in (('Floor','floor'),('Ceramic','azulejo')):
    base,normal,orm = [load(args.library/f'{source}_{tag}.png') for tag in ('basecolor','normal','orm')]
    if key=='Ceramic':
        # The shopfront is faded by sun and salt. Preserve the underglaze and the VTD grout relief.
        surface=load(DOCK/'wall/wall_basecolor.png')
        base=base*.52+surface*.48
        base*=np.array([.98,.93,.87],dtype='f')
        orm[:,:,1]=orm[:,:,1]*.70+55.
    write('T_'+key+'_BaseColor',base)
    write('T_'+key+'_Normal',normal)
    write('T_'+key+'_ORM',orm)
# Colour-neutral yarn for parameterised awnings. Retain the Dock07 VTD weave.
fabric = load(DOCK/'ochre/ochre_basecolor.png')
luma = fabric.mean(axis=2)/130.
write('T_Canvas_BaseColor', luma[:,:,None]*[220,206,182])
# The Blender source uses the Town tile with +Y tangent normal.
roof = load(TOWN/'T_Town_RoofTile_Normal.png')
roof[:,:,1]=255-roof[:,:,1]
write('T_Roof_Normal',roof)
(HERE/'sources.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf-8')
