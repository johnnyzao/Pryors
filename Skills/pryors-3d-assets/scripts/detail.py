"""python detail.py model.glb [more.glb]   Is the surface detail enough for where the piece is seen?

Per material, weighted by area: texels per metre, repeats, and how much relief, shade, gloss and colour the used texels hold.
LOW marks a value under the bar; it asks for a look, it does not judge the art. Needs numpy and Pillow.
"""
import io, json, struct, sys
import numpy as np
from PIL import Image
BAR = dict(density=200, relief=3.0, shade=.12, gloss=.10, colour=.10)  # texels per m, degrees, then 5-95 % spreads


def read(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; d = json.loads(b[20:20 + n]); s = 28 + n

    def acc(i):
        a = d['accessors'][i]; v = d['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; w = np.dtype(t).itemsize
        return np.ndarray((a['count'], k), t, b, s + v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', k*w), w)).copy()

    def image(ref):
        if ref is None: return None
        v = d['bufferViews'][d['images'][d['textures'][ref['index']]['source']]['bufferView']]; o = s + v.get('byteOffset', 0)
        return np.asarray(Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB'), 'f4')/255
    out = {}
    for node in d['nodes']:
        if 'mesh' not in node: continue
        scale = np.array(node.get('scale', (1, 1, 1)))
        for p in d['meshes'][node['mesh']]['primitives']:
            a = p['attributes']
            if 'TEXCOORD_0' not in a or 'material' not in p: continue
            i = acc(p['indices']).reshape(-1, 3); out.setdefault(p['material'], []).append((acc(a['POSITION'])[i]*scale, acc(a['TEXCOORD_0'])[i]))
    for m, parts in out.items():
        q = d['materials'][m]; pbr = q.get('pbrMetallicRoughness', {})
        yield q.get('name', m), np.concatenate([x[0] for x in parts]), np.concatenate([x[1] for x in parts]), image(pbr.get('baseColorTexture')), image(q.get('normalTexture')), image(pbr.get('metallicRoughnessTexture'))


def spread(v): return float(np.percentile(v, 95) - np.percentile(v, 5))


def main(path):
    print(path)
    for name, p, t, base, nor, orm in read(path):
        if base is None: print(f'  {name}: no colour map, skipped'); continue
        h, w = base.shape[:2]; area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)/2
        e, f = (t[:, 1] - t[:, 0])*(w, h), (t[:, 2] - t[:, 0])*(w, h); tex = abs(e[:, 0]*f[:, 1] - e[:, 1]*f[:, 0])/2
        ok = area > 1e-9; dens = np.sqrt(tex[ok]/area[ok]); order = np.argsort(dens); c = np.cumsum(area[ok][order])/area[ok].sum()
        density = dens[order][np.searchsorted(c, .5)]; worst = dens[order][np.searchsorted(c, .1)]
        # texels seen by the mesh, sampled evenly over the surface
        r = np.random.default_rng(1); k = r.choice(len(p), 40000, p=area/area.sum()); u, v = r.random((2, 40000, 1)); flip = u + v > 1; u, v = np.where(flip, 1 - u, u), np.where(flip, 1 - v, v)
        q = t[k, 0] + u*(t[k, 1] - t[k, 0]) + v*(t[k, 2] - t[k, 0]); y, x = (q[:, 1] % 1*h).astype(int) % h, (q[:, 0] % 1*w).astype(int) % w
        at = lambda m: None if m is None else m[(y*m.shape[0]//h), (x*m.shape[1]//w)]
        g = dict(density=density, colour=spread(at(base).mean(1))); n = at(nor)
        g['relief'] = 0. if n is None else float(np.degrees(np.arccos(np.clip((lambda z: z[:, 2]/np.linalg.norm(z, axis=1))(n*2 - 1), -1, 1))).mean())
        o = at(orm); g['shade'], g['gloss'] = (0., 0.) if o is None else (spread(o[:, 0]), spread(o[:, 1]))
        print(f'  {name}: {area.sum():.0f} m2, map {w}, one tenth of the surface under {worst:.0f} texels/m, repeats up to {np.ptp(t.reshape(-1, 2), 0).max():.1f}')
        for key, unit in (('density', 'texels/m'), ('relief', 'degrees'), ('shade', ''), ('gloss', ''), ('colour', '')): print(f"    {'LOW ' if g[key] < BAR[key] else 'ok  '}{key:8}{g[key]:8.2f} {unit}  (bar {BAR[key]})")


for a in sys.argv[1:]: main(a)
