import sys, pathlib, json,subprocess
from PIL import Image,ImageOps
from pathlib import Path
import os
root = next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
sys.path.insert(0, str(Path(os.getenv('VTD_ROOT', root/'output/pharmacy-gaia-01/surfaces/vtd'))/'tools'))
import layer_composite as lc
def pack(args):
    assert args[1:3]==["pbr","pack-orm"]
    Image.merge("RGB",[Image.open("sources/ao.png"),Image.open("vtd/roughness.png"),Image.open("vtd/metallic.png")]).save(P/"ORM.png")
lc.run=pack
sys.argv=["layer_composite.py","recipe.json","--out","vtd","--vtd","local-pillow-pack"]
lc.main()
Image.open("vtd/basecolor.png").save(P/"BaseColor.png")
im=Image.open("vtd/normal.png")
im.save(P/"Normal.png")
r,g,b=im.split()
Image.merge("RGB",(r,ImageOps.invert(g),b)).save(P/"DX.png")

