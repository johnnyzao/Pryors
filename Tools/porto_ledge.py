"""Blender background authoring of fractured granite shelves, in metres."""
import json
from math import cos, sin, tau
from pathlib import Path
from random import Random

import bpy

folder = Path(__file__).resolve().parents[1]/'Assets/Maps/PortoGaia/River'
rng = Random(829)
templates = []
for variant in range(7):
    outline = []
    for i in range(8):
        angle = tau*(i+rng.uniform(-.26,.26))/8
        outline.append((rng.uniform(2.4,4.6)*cos(angle),rng.uniform(1.1,2.4)*sin(angle)))
    vertices, faces = [], []
    for ring,(scale,h) in enumerate(((1.16,-2.5),(1,.35),(.77,1.12))):
        for i,(x,y) in enumerate(outline):
            vertices.append((x*scale+.16*ring,y*scale,h+.16*x+rng.uniform(-.2,.2)))
            if ring:
                a = 8*(ring-1)+i
                b = 8*(ring-1)+(i+1)%8
                faces.append((a,b,b+8,a+8))
    faces.extend([tuple(reversed(range(8))),tuple(range(16,24))])
    mesh = bpy.data.meshes.new('Shelf'+str(variant))
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.calc_loop_triangles()
    # Unreal uses clockwise winding. World projection keeps the grain at real scale.
    templates.append([[round(c,4) for c in mesh.vertices[j].co]
                      for tri in mesh.loop_triangles for j in reversed(tri.vertices)])
(folder/'ledges.json').write_text(json.dumps(templates,separators=(',',':'))+'\n')
