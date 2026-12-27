"""Rebuild the 810 square metre shop in Blender. Engine furniture comes entirely from the town plan."""
from pathlib import Path
import sys
import bpy
import json

HERE=Path(__file__).resolve().parent
PROJECT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
OUT=PROJECT/'output/pharmacy-gaia-02'
(OUT/'qa').mkdir(exist_ok=True,parents=True)
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'shell'),str(HERE/'inside'),str(HERE.parent)]
import shell,inside
from export_shop import deliver
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
boxes=shell.build()+inside.build()
bpy.context.view_layer.update()
deliver(sc,boxes,False,HERE,OUT,['quick'])
print('HALL_READY',len(boxes))
