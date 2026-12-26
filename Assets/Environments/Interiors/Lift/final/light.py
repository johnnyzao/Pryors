"""Works out the light of the lift's own lamps, with its bounces, into T_LiftLight.png (sRGB, 512). The game only reads the picture.
blender -b Lift.blend --python-exit-code 1 -P light.py -- <cabin|front|shaft>   writes maps/light_<name>.npz;   python light.py   joins them.

A white card that only the camera sees stands just before each wall and records the light that arrives there."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.append(str(HERE))
from lightmap import SIZE, SPOT  # noqa: E402
WARM, AMBER = (1, .90, .76), (1, .60, .26)
# group: spots with the place of the card on its remaining axis, and the side it looks to
CARDS = {'cabin': {'back': (-317.4, 1), 'side': (145.4, -1), 'door': (-50.6, -1), 'floor': (.9, 1), 'ceil': (233.6, -1)}, 'front': {'front': (.6, 1)}, 'shaft': {'wall': (159.4, -1), 'end': (-329.4, 1)}}
MIDDLE = {'cabin': .36, 'front': .22, 'shaft': .15}            # how bright the ordinary part of each group ends


def bake(group):
    import bpy
    from mathutils import Matrix, Vector
    s = bpy.context.scene; cm = lambda x, y, z: Vector((-x/100, y/100, z/100))

    def mat(name, colour, light=0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = 1
        if light: b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = light
        return m

    def box(lo, hi, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cm(*lo) + cm(*hi))/2); o = bpy.context.object; o.scale = [abs(b - a) for a, b in zip(cm(*lo), cm(*hi))]; o.data.materials.append(m); return o
    grey, lamp, off = mat('grey', (.30, .29, .27)), mat('lit', WARM, 9), mat('off', (.6, .6, .6)); amber = mat('amber', AMBER, 9)
    for o in list(s.objects):
        part = o.name[len('SM_Lift_'):-5]; o.hide_render = not o.name.endswith('LOD0') or 'Glass' in o.name or 'Sign' in o.name or group == 'shaft'
        if 'Glow' in o.name: o.data.materials[0] = lamp if (part == 'CabinGlow') == (group == 'cabin') else off
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    for l in list(n.inputs['Metallic'].links) + list(n.inputs['Normal'].links): m.node_tree.links.remove(l)
                    n.inputs['Metallic'].default_value = 0
    if group != 'front':                                    # the walls of the shaft round the cabin
        for lo, hi in (((-340, -170, -300), (-330, 170, 500)), ((-330, 160, -300), (-20, 170, 500)), ((-330, -170, -300), (-20, -160, 500))): box(lo, hi, grey)
        box((-20, -170, -300), (-19.4, 170, 500), grey) if group == 'shaft' else None
    if group == 'shaft':
        for k in range(-3, 5):                              # several lines, each reaching its neighbours
            z = 45 + 90*k; [box((x0, y0, z - 1.4), (x1, y1, z + 1.4), amber) for y0, y1 in ((157.6, 160), (-160, -157.6)) for x0, x1 in ((-300, -190), (-160, -60))]; box((-330, -125, z - 1.4), (-327.6, 125, z + 1.4), amber)
    if group == 'front':                                    # inside of the container before it
        pale, wood = mat('pale', (.42, .43, .39)), mat('wood', (.16, .07, .03))
        for lo, hi, m in (((0, 238, 0), (870, 245, 270), pale), ((0, -245, 0), (870, -238, 270), pale), ((0, -245, 262), (870, 245, 270), pale), ((0, -245, -8), (870, 245, 0), wood)): box(lo, hi, m)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.clip_start = .001; cam.clip_end = .05; c = bpy.data.objects.new('c', cam); s.collection.objects.link(c); s.camera = c; card = mat('card', (1, 1, 1))
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 160; s.cycles.use_denoising = True; s.cycles.max_bounces = s.cycles.diffuse_bounces = 5; s.render.threads_mode = 'FIXED'; s.render.threads = 5; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'
    out = {}
    for name, (at, look) in CARDS[group].items():
        (_, _, w_, h_), U, V = SPOT[name]; k = 3 - U[0] - V[0]
        def place(u, v): q = [0, 0, 0]; q[U[0]], q[V[0]], q[k] = U[1] + (U[2] - U[1])*u, V[1] + (V[2] - V[1])*v, at; return cm(*q)
        p = [place(*q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))]; me = bpy.data.meshes.new(name); me.from_pydata(p, [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, me); me.materials.append(card); s.collection.objects.link(o)
        for t in ('diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter'): setattr(o, 'visible_' + t, False)
        n = [0, 0, 0]; n[k] = look; n = Vector((-n[0], n[1], n[2])); X, Yv = (p[1] - p[0]), (p[0] - p[3]); W, H = X.length, Yv.length
        c.matrix_world = Matrix.Translation(sum(p, Vector())/4 + n*.012) @ Matrix((X.normalized(), n.cross(X.normalized()) if n.cross(X).dot(Yv) > 0 else -n.cross(X.normalized()), n)).transposed().to_4x4()
        flip = X.normalized().cross(Yv.normalized()).dot(n) < 0                                                   # seen from behind: the picture is turned over
        if flip: c.matrix_world = Matrix.Translation(sum(p, Vector())/4 + n*.012) @ Matrix((-X.normalized(), Yv.normalized(), n)).transposed().to_4x4()
        s.render.resolution_x, s.render.resolution_y = w_*2, h_*2; s.render.pixel_aspect_x = 1; s.render.pixel_aspect_y = (H/h_)/(W/w_) if (H/h_) >= (W/w_) else 1
        if (H/h_) < (W/w_): s.render.pixel_aspect_x = (W/w_)/(H/h_)
        cam.ortho_scale = max(W, H) if True else 0; cam.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'
        f = HERE/f'maps/_{name}.exr'; s.render.filepath = str(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(f)); a = np.array(im.pixels[:], 'f4').reshape(h_*2, w_*2, 4)[::-1, :, :3]; f.unlink()
        a = a[:, ::-1] if flip else a; out[name] = a.reshape(h_, 2, w_, 2, 3).mean((1, 3)); bpy.data.objects.remove(o); print('LIGHT', name, out[name].mean((0, 1)).round(3), out[name].max().round(2))
    np.savez(HERE/f'maps/light_{group}.npz', **out)


def join():
    from PIL import Image
    from scipy.ndimage import gaussian_filter, grey_closing
    A = np.zeros((SIZE, SIZE, 3)); hold = lambda n, v: A.__setitem__(np.s_[SPOT[n][0][1] - 4:SPOT[n][0][1] + SPOT[n][0][3] + 4, SPOT[n][0][0] - 4:SPOT[n][0][0] + SPOT[n][0][2] + 4], np.pad(v, ((4, 4), (4, 4), (0, 0)), 'edge'))
    for g, middle in MIDDLE.items():
        d = dict(np.load(HERE/f'maps/light_{g}.npz')); gain = middle/np.median(np.concatenate([v.max(2).ravel() for n, v in d.items() if n != 'ceil']))
        for n, v in d.items():
            v = grey_closing(np.pad(v, ((20, 20), (20, 20), (0, 0)), 'edge'), (21, 21, 1), mode='nearest')      # places inside a frame or a plate take the light beside them
            v = gaussian_filter(v, (1, 1, 0))[20:-20, 20:-20]*gain; k = v.max(2, keepdims=True); hold(n, v*np.where(k > .6, .6 + .4*(1 - np.exp(-(k - .6)/.4)), k)/np.maximum(k, 1e-6))    # soft shoulder beside the lamps
    _, _, w, h = SPOT['below'][0]; hold('below', np.repeat(np.load(HERE/'maps/light_shaft.npz')['end'].mean(1, keepdims=True), w, 1)*0 + np.array(AMBER)*.10); hold('dim', np.ones((24, 24, 3))*np.array(WARM)*.10)
    A = np.where(A <= .0031308, 12.92*A, 1.055*np.clip(A, 1e-9, 1)**(1/2.4) - .055); Image.fromarray((A*255 + .5).astype('u1')).save(HERE/'T_LiftLight.png', optimize=True)


if __name__ == '__main__': bake(sys.argv[-1]) if '--' in sys.argv else join()
