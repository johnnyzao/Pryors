"""Run python prepare.py followed by blender -b -t 4 --factory-startup -P model.py."""
from PIL import Image,ImageOps
from pathlib import Path
out=Path(__file__).resolve().parent
assets=out.parents[2]/'Environments'
for src,dest in [(assets/'Shared/Town/T_Town_RoofTile_Normal.png','roof_gl.png'),(assets/'Pharmacy/surfaces/maps/wood_normal.png','wood_dx.png')]:
    r,g,b=Image.open(src).convert('RGB').split()
    Image.merge('RGB',(r,ImageOps.invert(g),b)).save(out/dest)
