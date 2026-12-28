"""Light of the fixed lamps of a closed place, with its bounces, worked out once into a small picture that the game only reads.

A room is described once and used by the build, the bake and the picture. Centimetres in the axes of Unreal, Blender x is -x/100:
  SPOTS = {'wall': ((3, 3, 250, 50), (0, -604, 604), (2, 278, 16)), 'full': ((112, 191, 16, 16), None, None)}
          name: rectangle on the picture (x, y, w, h), axis with its values from left to right, axis with its values from top to bottom.
          None marks a plain square, for lit lamps ("full") and for places hardly seen ("dim"). Leave 6 pixels between rectangles.
  CARDS = {'wall': (237.5, -1)}     where the white card stands on the remaining axis, just before the surface, and the side it looks to

  second(o, SIZE, SPOTS, choose)    in build.py, for every object: the UV channel "Light". choose(normal, middle, uv) gives the name of a spot,
                                    uv is the middle of the face on the sheet with v from the top. Only position and direction may decide,
                                    so the three levels share the picture
  mat, box                          simple scene: walls, floor, ceiling, what stands in the way and the lamps, with "light" above 0
  bake('maps/light.npz', SPOTS, CARDS)                      in Blender, records the light of the open scene
  join('T_XLight.png', SIZE, SPOTS, [(npz, middle, measure)], {'full': 1, 'dim': .08})     in Python, joins one or more bakes
          middle: how bright the ordinary part ends, .34 for a room, .15 for a shaft. measure(d) gives the values that set the level,
          by default everything but spots whose name starts by "ceil"
Needs numpy; join also scipy and Pillow. Complete example at the end of references/detail.md, Light."""
import numpy as np
WARM = (1, .90, .76)


def second(o, size, spots, choose):
    first = o.data.uv_layers[0]; layer = o.data.uv_layers.new(name='Light'); T = o.location; cm = lambda q: (-(q[0] + T[0])*100, (q[1] + T[1])*100, (q[2] + T[2])*100)
    for p in o.data.polygons:
        u = [first.data[i].uv for i in p.loop_indices]; mid = (sum(q[0] for q in u)/len(u), 1 - sum(q[1] for q in u)/len(u))
        (x, y, w, h), U, V = spots[choose((-p.normal[0], p.normal[1], p.normal[2]), cm(p.center), mid)]
        for i in p.loop_indices:
            q = cm(o.data.vertices[o.data.loops[i].vertex_index].co); s, t = [min(max((q[k] - a)/(b - a), 0), 1) for k, a, b in (U, V)] if U else (.5, .5)
            layer.data[i].uv = ((x + .5 + s*(w - 1))/size, 1 - (y + .5 + t*(h - 1))/size)
    o.data.uv_layers.active_index = 0


def _cm(x, y, z):
    from mathutils import Vector
    return Vector((-x/100, y/100, z/100))


def mat(name, colour, light=0):
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*colour, 1); b.inputs['Roughness'].default_value = 1
    if light: b.inputs['Emission Color'].default_value = (*colour, 1); b.inputs['Emission Strength'].default_value = light
    return m


def box(lo, hi, m):
    import bpy
    a, b = _cm(*lo), _cm(*hi); bpy.ops.mesh.primitive_cube_add(size=1, location=(a + b)/2); o = bpy.context.object; o.scale = [abs(q - p) for p, q in zip(a, b)]; o.data.materials.append(m); return o


def bake(out, spots, cards, samples=200):
    import bpy
    from pathlib import Path
    from mathutils import Matrix, Vector
    out = Path(out).resolve(); s = bpy.context.scene; w = bpy.data.worlds.new('black'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    cam = bpy.data.cameras.new('card'); cam.type = 'ORTHO'; cam.clip_start, cam.clip_end = .001, .05; c = bpy.data.objects.new('card', cam); s.collection.objects.link(c); s.camera = c; card = mat('card', (1, 1, 1)); r = s.render
    r.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = s.cycles.diffuse_bounces = 6; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'; r.resolution_percentage = 100; got = {}
    for name, (at, look) in cards.items():
        (_, _, w_, h_), U, V = spots[name]; k = 3 - U[0] - V[0]
        def place(u, v): q = [0, 0, 0]; q[U[0]], q[V[0]], q[k] = U[1] + (U[2] - U[1])*u, V[1] + (V[2] - V[1])*v, at; return _cm(*q)
        p = [place(*q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))]; me = bpy.data.meshes.new(name); me.from_pydata(p, [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(name, me); me.materials.append(card); s.collection.objects.link(o)
        for t in ('diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter'): setattr(o, 'visible_' + t, False)       # only the camera sees the card
        n = [0, 0, 0]; n[k] = look; n = _cm(*n).normalized(); X, Up = p[1] - p[0], p[0] - p[3]; W, H = X.length, Up.length; flip = X.cross(Up).dot(n) < 0
        c.matrix_world = Matrix.Translation(sum(p, Vector())/4 + n*.012) @ Matrix((X.normalized()*(-1 if flip else 1), Up.normalized(), n)).transposed().to_4x4()
        a, b = W/w_, H/h_; r.resolution_x, r.resolution_y, r.pixel_aspect_x, r.pixel_aspect_y = w_*2, h_*2, max(1, a/b), max(1, b/a); cam.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'; cam.ortho_scale = max(W, H)
        f = out.with_name(f'_{name}.exr'); r.filepath = str(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(f)); v = np.array(im.pixels[:], 'f4').reshape(h_*2, w_*2, 4)[::-1, :, :3]; f.unlink()
        got[name] = (v[:, ::-1] if flip else v).reshape(h_, 2, w_, 2, 3).mean((1, 3)); bpy.data.objects.remove(o); print('LIGHT', name, 'mean', got[name].mean().round(3), 'top', got[name].max().round(2))
    np.savez(out, **got)


def join(png, size, spots, bakes, plain, colour=WARM):
    from PIL import Image
    from scipy.ndimage import gaussian_filter, grey_closing
    A = np.zeros((size, size, 3)); G = 3

    def hold(name, v): x, y, w, h = spots[name][0]; A[y - G:y + h + G, x - G:x + w + G] = np.pad(v, ((G, G), (G, G), (0, 0)), 'edge')
    for npz, middle, *measure in bakes:
        d = dict(np.load(npz)); q = measure[0](d) if measure else np.concatenate([v.max(2).ravel() for n, v in d.items() if not n.startswith('ceil')]); gain = middle/np.median(q); assert np.isfinite(gain), f'{npz}: no light reaches the walls'
        for n, v in d.items():
            v = grey_closing(np.pad(v, ((12, 12), (12, 12), (0, 0)), 'edge'), (9, 9, 1), mode='nearest')                   # places inside a frame take the light beside them
            v = gaussian_filter(v, (.8, .8, 0))[12:-12, 12:-12]*gain; k = v.max(2, keepdims=True); hold(n, v*np.where(k > .6, .6 + .4*(1 - np.exp(-(k - .6)/.4)), k)/np.maximum(k, 1e-6))    # soft beside the lamps
    for n, v in plain.items(): hold(n, np.ones((spots[n][0][3], spots[n][0][2], 3))*np.array(colour)*v)
    A = np.where(A <= .0031308, 12.92*A, 1.055*np.clip(A, 1e-9, 1)**(1/2.4) - .055); Image.fromarray((np.clip(A, 0, 1)*255 + .5).astype('u1')).save(png, optimize=True)
