"""Works out the light of the two lamps of the container, with its bounces, into T_ContainerInsideLight.png (sRGB, 256).
blender -b --factory-startup --python-exit-code 1 -P light.py    writes maps/light.npz;    python light.py    makes the picture."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.append(str(HERE))
from lightmap import SIZE, SPOT  # noqa: E402
WARM = (1, .90, .76); CARDS = {'wall': (237.5, -1), 'ceil': (269.5, -1), 'floor': (16.8, 1), 'end': (-602.8, 1)}; MIDDLE = .34


def bake():
    import bpy
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; cm = lambda x, y, z: Vector((-x/100, y/100, z/100))

    def mat(name, colour, light=0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = 1
        if light: b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = light
        return m

    def box(lo, hi, m): bpy.ops.mesh.primitive_cube_add(size=1, location=(cm(*lo) + cm(*hi))/2); o = bpy.context.object; o.scale = [abs(b - a) for a, b in zip(cm(*lo), cm(*hi))]; o.data.materials.append(m)
    wall, wood, teal, lit = mat('wall', (.38, .37, .32)), mat('wood', (.11, .065, .035)), mat('teal', (.035, .085, .085)), mat('lit', WARM, 12)
    for lo, hi, m in (((-610, 238.7, 0), (610, 245, 285), wall), ((-610, -245, 0), (610, -238.7, 285), wall), ((-612, -245, 0), (-603.7, 245, 285), wall), ((-610, -245, 277.6), (610, 245, 285), wall), ((-610, -245, 8), (610, 245, 16), wood),
                      ((-273, -235, 16), (-265, -100, 277.6), teal), ((-273, 100, 16), (-265, 235, 277.6), teal), ((-273, -100, 236), (-265, 100, 277.6), teal), ((-588, -151, 16), (-295, 151, 100), wall), ((-588, -151, 248), (-295, 151, 256), wall)): box(lo, hi, m)
    for x in (20, 390): box((x - 5.5, -56, 270.4), (x + 5.5, 56, 270.8), lit)
    for y0, y1 in ((-130, -26), (26, 130)): box((-265, y0, 266), (-262, y1, 270), lit)
    for y in (-130, 130): box((-560, y - 3, 247), (-330, y + 3, 247.6), lit)          # what leaves the cabin through its glass
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.clip_start, cam.clip_end = .001, .05; c = bpy.data.objects.new('c', cam); s.collection.objects.link(c); s.camera = c; card = mat('card', (1, 1, 1))
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 200; s.cycles.use_denoising = True; s.cycles.max_bounces = s.cycles.diffuse_bounces = 6; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; out = {}
    for name, (at, look) in CARDS.items():
        (_, _, w_, h_), U, V = SPOT[name]; k = 3 - U[0] - V[0]
        def place(u, v): q = [0, 0, 0]; q[U[0]], q[V[0]], q[k] = U[1] + (U[2] - U[1])*u, V[1] + (V[2] - V[1])*v, at; return cm(*q)
        p = [place(*q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))]; me = bpy.data.meshes.new(name); me.from_pydata(p, [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, me); me.materials.append(card); s.collection.objects.link(o)
        for t in ('diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter'): setattr(o, 'visible_' + t, False)
        n = [0, 0, 0]; n[k] = look; n = Vector((-n[0], n[1], n[2])); X, Up = p[1] - p[0], p[0] - p[3]; W, H = X.length, Up.length; flip = X.cross(Up).dot(n) < 0
        c.matrix_world = Matrix.Translation(sum(p, Vector())/4 + n*.012) @ Matrix((X.normalized()*(-1 if flip else 1), Up.normalized(), n)).transposed().to_4x4()
        s.render.resolution_x, s.render.resolution_y = w_*2, h_*2; a, b = W/w_, H/h_; s.render.pixel_aspect_x, s.render.pixel_aspect_y = max(1, a/b), max(1, b/a); cam.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'; cam.ortho_scale = max(W, H)
        f = HERE/f'maps/_{name}.exr'; s.render.filepath = str(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(f)); a = np.array(im.pixels[:], 'f4').reshape(h_*2, w_*2, 4)[::-1, :, :3]; f.unlink()
        a = a[:, ::-1] if flip else a; out[name] = a.reshape(h_, 2, w_, 2, 3).mean((1, 3)); bpy.data.objects.remove(o); print('LIGHT', name, out[name].mean((0, 1)).round(3), out[name].max().round(2))
    np.savez(HERE/'maps/light.npz', **out)


def join():
    from PIL import Image
    from scipy.ndimage import gaussian_filter, grey_closing
    A = np.zeros((SIZE, SIZE, 3)); d = dict(np.load(HERE/'maps/light.npz')); G = 3
    def hold(n, v): x, y, w, h = SPOT[n][0]; A[y - G:y + h + G, x - G:x + w + G] = np.pad(v, ((G, G), (G, G), (0, 0)), 'edge')
    front = slice(75, 240); gain = MIDDLE/np.median(np.concatenate([d[n][:, front].max(2).ravel() for n in ('wall', 'floor')]))       # the room before the lift sets the level
    for n, v in d.items():
        v = grey_closing(np.pad(v, ((12, 12), (12, 12), (0, 0)), 'edge'), (9, 9, 1), mode='nearest'); v = gaussian_filter(v, (.8, .8, 0))[12:-12, 12:-12]*gain; k = v.max(2, keepdims=True)
        hold(n, v*np.where(k > .6, .6 + .4*(1 - np.exp(-(k - .6)/.4)), k)/np.maximum(k, 1e-6))
    hold('full', np.ones((16, 16, 3))*WARM); hold('dim', np.ones((16, 16, 3))*np.array(WARM)*.08)
    A = np.where(A <= .0031308, 12.92*A, 1.055*np.clip(A, 1e-9, 1)**(1/2.4) - .055); Image.fromarray((A*255 + .5).astype('u1')).save(HERE/'T_ContainerInsideLight.png', optimize=True)


if __name__ == '__main__':
    try: import bpy  # noqa: F401
    except ImportError: join()
    else: bake()
