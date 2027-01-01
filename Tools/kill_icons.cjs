const {execFileSync} = require('node:child_process')
const site = execFileSync('python', ['-B', '-c', 'import cv2,pathlib;print(pathlib.Path(cv2.__file__).parent.parent)']).toString().trim()
const output = process.argv[2] || 'Source/Pryors/UI/PryorsKillIcons.h'
execFileSync(process.env.BLENDER || 'blender', ['-b', '--factory-startup', '--python-exit-code', '1',
  '--python-expr', String.raw`
import bpy, sys, numpy as np
from pathlib import Path
sys.path.append(sys.argv[-2])
import cv2

names = 'MK4A PX9S R880 AWX KA47 MX7 GR12 VX9 DesertHawk R38 T45 LB6 G200'.split()

def silhouette(name):
    base = Path('Assets/Equipment/Weapons') / name / 'Base'
    if name == 'MK4A':
        base /= name
    source = base / 'export' / f'SM_{name}_LOD0.fbx'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source.resolve(strict=True)), use_image_search=False)
    parts = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        vertices = np.empty(len(mesh.vertices)*3, 'f')
        mesh.vertices.foreach_get('co', vertices)
        faces = np.empty(len(mesh.loop_triangles)*3, 'i')
        mesh.loop_triangles.foreach_get('vertices', faces)
        matrix = np.array(obj.matrix_world)
        world = vertices.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]
        parts.append(world[faces][:,[0,2]] * [1,-1])

    # Preserve the approved 2400-pixel side mask and 8x coverage pass.
    points = np.concatenate(parts).astype('f')
    points -= points.min(0)
    points *= np.float32(2399) / points[:,0].max()
    height = round(points[:,1].max()) + 1
    mask = np.zeros((height,2400), np.uint8)
    for triangle in np.rint(points).astype('i').reshape(-1,3,2):
        cv2.fillConvexPoly(mask, triangle, 255)
    w = round(2400 * min(440/2400, 176/height))
    h = round(height*w/2400)
    canvas = np.zeros((176,440), np.uint8)
    x, y = (440-w)//2, (176-h)//2
    canvas[y:y+h,x:x+w] = cv2.resize(mask, (w,h), interpolation=cv2.INTER_AREA)
    return cv2.resize(canvas, (55,22), interpolation=cv2.INTER_AREA) >= 85

lines = ['#pragma once', '// Generated from thin LOD0 side projections by Tools/kill_icons.cjs. Coordinates on a 55 x 22 HUD grid.',
         'namespace PryorsKillIcons', '{', '    struct FSpan { uint8 X,Y,W,H; };']
for name in names:
    spans = []
    for y, row in enumerate(silhouette(name)):
        for left, right in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
            for span in spans:
                x, top, width, height = span
                if x == left and width == right-left and top+height == y:
                    span[3] += 1
                    break
            else:
                spans.append([left,y,right-left,1])
    if not spans:
        raise ValueError(name)
    print(name, len(spans))
    items = ['{%d,%d,%d,%d}' % tuple(s) for s in spans]
    lines.append('    inline constexpr FSpan '+name+'[]={')
    lines.append(',\n'.join('        '+','.join(items[i:i+6]) for i in range(0,len(items),6)))
    lines.append('    };')
lines.extend(['    inline TConstArrayView<FSpan> Weapon(uint8 Id)', '    {', '        switch (Id)', '        {'])
lines.extend(f'        case {i}: return MakeArrayView({name});' for i,name in enumerate(names))
lines.extend(['        default: return {};', '        }', '    }', '}', ''])
Path(sys.argv[-1]).write_text('\n'.join(lines))
`, '--', site, output], {stdio: 'inherit'})
