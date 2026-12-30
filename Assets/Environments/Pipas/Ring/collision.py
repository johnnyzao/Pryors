"""blender -b FightRing.blend -P collision.py. Writes the boxes of the tyres and drums into prop.json, from the model itself."""
import json
import math
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
points = {n: [o.matrix_world @ v.co for v in o.data.vertices] for n in ('Tyres', 'Drums') for o in [bpy.data.objects[f'SM_FightRing_{n}_LOD0']]}
P = {n: [(-v.x*100, v.y*100, v.z*100) for v in q] for n, q in points.items()}                    # Unreal axes, centimetres
boxes = []
for part, places in (('Tyres', [math.radians(h*180 + 17.5 + (i + .5)*145/8) for h in (0, 1) for i in range(8)]),
                     ('Drums', [math.radians(45 + 90*i + (3, -4, 2, -2)[i]) for i in range(4)])):
    for a in places:
        c, s = math.cos(a), math.sin(a)
        r = 388 if part == 'Tyres' else 585
        near = [(x*c + y*s, -x*s + y*c, z) for x, y, z in P[part] if math.dist((x, y), (r*c, r*s)) < 61]
        if part == 'Drums': near = [q for q in near if q[2] < 89]                                 # the thin pipe does not stop anyone
        low, high = [min(q[k] for q in near) for k in range(3)], [max(q[k] for q in near) for k in range(3)]
        low[2] = -5
        m = [(p + q)/2 for p, q in zip(low, high)]
        boxes.append(dict(centre_cm=[round(m[0]*c - m[1]*s, 1), round(m[0]*s + m[1]*c, 1), round(m[2], 1)],
                          size_cm=[round(q - p, 1) for p, q in zip(low, high)], yaw=round(math.degrees(a), 2)))
main = [(-v.x*100, v.y*100, v.z*100) for n in ('Tyres', 'Chain', 'Drums') for o in [bpy.data.objects[f'SM_FightRing_{n}_LOD0']] for w in o.data.vertices for v in [o.matrix_world @ w.co]]
every = main + [(-v.x*100, v.y*100, v.z*100) for n in ('Lens', 'Floor') for o in [bpy.data.objects[f'SM_FightRing_{n}_LOD0']] for w in o.data.vertices for v in [o.matrix_world @ w.co]]
size = lambda q: [round(max(p[k] for p in q) - min(p[k] for p in q), 2) for k in (1, 0, 2)]
S = json.loads((HERE/'prop.json').read_text(encoding='utf-8'))
S.update(mount='ground', content='Pipas/Ring', size_cm=size(every), meshes={
    '': dict(parts=['Tyres', 'Chain', 'Drums'], size_cm=size(main), collision=boxes),
    'Lens': dict(parts=['Lens'], glow='M_FightRingLens', collision=[]),
    'Floor': dict(parts=['Floor'], family='FightRingFloor', collision=[])})
(HERE/'prop.json').write_text(json.dumps(S, indent=1) + '\n', encoding='utf-8')
print('BOXES', len(boxes), S['size_cm'], S['meshes']['']['size_cm']); [print(b) for b in boxes]
