"""Exporta o carro atual do jogo para a preview: python -B exportar.py <carro>

Lê output/<carro>-light (a mesma malha de que saem os ficheiros do jogo) e confirma que é igual a Content/Pryors/Fleet/<carro>.fvc.
zonas/<carro>.json diz que materiais e peças pertencem a cada zona. O que não estiver lá fica como no jogo.
Escreve <pasta>/carro.glb e quatro texturas. Não altera nada fora desta pasta.
Com --desenho escreve em <pasta>-skins, com a segunda projeção de textura para os desenhos (camada.py) e camada.npz.
"""
import json
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT / "Tools/Atelier/CarBody"
car = sys.argv[1]
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf8")
sys.path[:0] = [str(TOOLS / "cars" / car), str(TOOLS)]
import game_car as G  # noqa: E402
import look  # noqa: E402
from fvc import read  # noqa: E402

work = ROOT / f"output/{car}-light"
rules = json.loads((HERE / f"zonas/{car}.json").read_text("utf8"))
drawing = "--desenho" in sys.argv
out = HERE / (rules["pasta"] + "-skins" * drawing)
out.mkdir(exist_ok=True)

# a malha do jogo, ainda com o nome de cada material
m, slots, parts, pivots = G.low(work)
glass = ~G.drawn(m, slots)
m["uv"] = np.zeros((len(m["p"]), 3, 2))
m["uv"][~glass] = np.load(work / "uv.npy") * [1, -1] + [0, 1]
m = G.whole(m, slots, parts, look)
slots, parts = np.array(slots), np.array(parts)

# é mesmo o carro instalado?
game = []
for file in (car, car + "Bay"):
    for pivot, sections in read(ROOT / f"Content/Pryors/Fleet/{file}.fvc").values():
        game += [v[:, :3] + pivot for _, v in sections]
a, b = np.concatenate(game), m["p"].reshape(-1, 3)
same = len(a) == len(b) and max(cKDTree(a).query(b)[0].max(), cKDTree(b).query(a)[0].max()) < .05
print("igual ao carro do jogo:", same, len(m["p"]), "triângulos")
assert same, f"output/{car}-light não corresponde ao carro instalado"

slot, part = slots[m["slot"]], parts[m["part"]]
zone = np.where(slot == "paint", "corpo", "resto").astype("U12")
for z, name in dict(window="vidro", glass="vidro_farol", LampRun="luz_frente", LampHead="luz_frente", LampTail="luz_tras", LampBrake="luz_travao").items():
    zone[slot == z] = name
data = np.concatenate([m["p"], m["n"], m["uv"]], 2)


def split(face, g):
    """Corta um triângulo pela linha g = 0. A superfície fica no mesmo sítio."""
    up, down = [], []
    for i in range(3):
        j = (i + 1) % 3
        (up if g[i] >= 0 else down).append(face[i])
        if (g[i] >= 0) != (g[j] >= 0):
            x = face[i] + (face[j] - face[i]) * g[i] / (g[i] - g[j])
            up.append(x)
            down.append(x)
    fan = lambda q: [[q[0], q[k], q[k + 1]] for k in range(1, len(q) - 1)]
    return fan(up), fan(down)


for r in rules["zonas"]:
    on = np.isin(slot, r["materiais"]) & np.isin(part, r["partes"])
    middle = data[..., :3].mean(1)
    if "x" in r:
        on &= (middle[:, 0] > r["x"][0]) & (middle[:, 0] < r["x"][1])
    if "fora" in r:
        on &= abs(middle[:, 1]) > r["fora"]
    if "acima" in r:
        line = np.array(r["acima"], float)
        g = data[..., 2] - np.interp(data[..., 0], *line.T)
        cut = np.flatnonzero(on & (g.min(1) < 0) & (g.max(1) > 0))
        zone[on & (g.min(1) >= 0)] = r["zona"]
        extra, name, home = [], [], []
        for k in cut:
            for faces, z in zip(split(data[k], g[k]), (r["zona"], zone[k])):
                extra += faces
                name += [z] * len(faces)
                home += [part[k]] * len(faces)
        if len(cut):
            keep = np.ones(len(data), bool)
            keep[cut] = False
            data = np.concatenate([data[keep], np.array(extra)])
            zone, part, slot = np.r_[zone[keep], name], np.r_[part[keep], home], np.r_[slot[keep], ["paint"] * len(name)]
    else:
        zone[on] = r["zona"]
print({str(z): int((zone == z).sum()) for z in np.unique(zone)})

if drawing:
    import camada
    second = camada.build(data, zone, part, {str(p): np.array(pivots[i], float) for i, p in enumerate(parts)}, rules, out, slot)
    zone[(zone == "segunda") & (slot != "paint")] = "terceira"  # chapa que no jogo não é pintura: a página tem de a pintar toda
else:
    second = np.zeros((len(data), 3, 0))
data = np.concatenate([data, second], 2)

# GLB: um nó por peça, com o eixo da dobradiça, e uma malha por zona. Metros, Y para cima
blob, views, access, meshes, nodes = bytearray(), [], [], [], []


def add(x, kind, target, low=False):
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=x.nbytes, target=target))
    blob.extend(x.tobytes())
    blob.extend(b"\0" * (-len(blob) % 4))
    a = dict(bufferView=len(views) - 1, componentType=5126 if target == 34962 else 5125, count=len(x), type=kind)
    if low:
        a |= dict(min=x.min(0).tolist(), max=x.max(0).tolist())
    access.append(a)
    return len(access) - 1


names = sorted(set(zone))
for i, p in enumerate(parts):
    prims = []
    for z in names:
        f = (part == p) & (zone == z)
        if not f.any():
            continue
        v = data[f].reshape(-1, data.shape[2]).copy()
        v[:, :3] = (v[:, :3] - pivots[i]) * .01
        v = v[:, [0, 2, 1, 3, 5, 4, *range(6, v.shape[1])]].astype("<f4")
        v[:, 3:6] /= np.maximum(np.linalg.norm(v[:, 3:6], axis=1, keepdims=True), 1e-9)
        u, back = np.unique(v, axis=0, return_inverse=True)
        prims.append(dict(attributes=dict(POSITION=add(u[:, :3], "VEC3", 34962, True), NORMAL=add(u[:, 3:6], "VEC3", 34962), TEXCOORD_0=add(u[:, 6:8], "VEC2", 34962)) | (dict(TEXCOORD_1=add(u[:, 8:], "VEC2", 34962)) if drawing and z in ("corpo", "segunda", "terceira", "jantes") else {}),
                          indices=add(back.ravel().astype("<u4"), "SCALAR", 34963), material=names.index(z)))
    if prims:
        meshes.append(dict(name=str(p), primitives=prims))
        nodes.append(dict(name=str(p), mesh=len(meshes) - 1, translation=(np.array(pivots[i])[[0, 2, 1]] * .01).tolist()))
doc = dict(asset=dict(version="2.0", generator="exportar.py"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes,
           materials=[dict(name=z) for z in names], accessors=access, bufferViews=views, buffers=[dict(byteLength=len(blob))])
text = json.dumps(doc).encode()
text += b" " * (-len(text) % 4)
(out / "carro.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)

# texturas do jogo, separadas por canais que o browser não estraga
T = car.capitalize()
image = lambda kind: Image.open(ROOT / f"Assets/Vehicles/{T}/Atlas/T_{T}_{kind}.png")
r, g, b, paint = image("Base").split()
shade, rough, metal, lacquer = image("Mask").split()
Image.merge("RGB", (r, g, b)).save(out / "cor.png")
Image.merge("RGB", (paint, rough, metal)).save(out / "dados.png")
Image.merge("RGB", (shade, lacquer, lacquer)).save(out / "extra.png")
r, g, b = image("Normal").convert("RGB").split()
Image.merge("RGB", (r, g.point(lambda v: 255 - v), b)).save(out / "relevo.png")
print("escrito", out, round((out / "carro.glb").stat().st_size / 1e6, 1), "MB")
