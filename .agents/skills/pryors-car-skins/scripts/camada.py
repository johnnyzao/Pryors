"""Segunda projeção de textura, só para os desenhos das skins. Chamada por exportar.py --desenho.

Cada lado tem o seu lugar na folha, por isso o texto lê-se dos dois lados. Os desenhos não são colados à folha: cada ponto da folha
sabe onde fica no carro e vai buscar a cor a um dos quadros em centímetros (QUADROS). Assim o desenho passa por portas e guarda-lamas sem saltos.
"""
import json
from pathlib import Path
import sys

import numpy as np

SIZE = 2048
GAP = 1.2  # cm entre bocados
# quadro: largura (u0, u1) e altura (v0, v1) em cm. u cresce para a direita de quem olha, v para cima
QUADROS = dict(esquerda=(-220, 220, 10, 230), direita=(-220, 220, 10, 230), capo=(-90, 90, -215, -45), tejadilho=(-75, 75, -215, 110), frente=(-95, 95, 15, 100), tras=(-95, 95, 15, 145), roda=(-26, 26, -26, 26))

# medidas do carro. Os valores são os do Tartan; zonas/<carro>.json muda os que forem diferentes em "medidas"
MEDIDAS = dict(ombro=[[-215, 70], [-190, 82], [-150, 88], [150, 88], [190, 82], [215, 70]],  # [x, meia largura] da chapa
               topo=112,  # acima disto, o que olha para cima é tejadilho; abaixo, capô
               capo_x=60, frente_x=140, tras_x=-140, espelho_y=91,
               pecas_capo=["Hood"], pecas_espelho=["Front-1", "Front1"], quadros={},
               meio=None,    # carros baixos: [x, meia largura] do que se desenha visto de cima; à frente de capo_x é capô, atrás é tejadilho
               meio_z=None,  # [x, altura] acima da qual isso vale
               prateleira=None,  # [x, meia largura, z0, z1] do para-choques de trás que se desenha com a traseira
               asa=None)     # material da asa: tem lugar próprio na folha, porque tapa a tampa que está por baixo


def usar(medidas):
    MEDIDAS.update({k: v for k, v in medidas.items() if k != "quadros"})
    QUADROS.update({k: tuple(v) for k, v in medidas.get("quadros", {}).items()})
    unknown = set(medidas) - set(MEDIDAS) | set(QUADROS) - {"esquerda", "direita", "capo", "tejadilho", "frente", "tras", "roda"}
    assert not unknown, unknown


# desenho.py e guia.py recebem a pasta da skin: usam as medidas com que o carro foi exportado
for _a in sys.argv[1:]:
    if (Path(_a) / "fontes/medidas.json").is_file():
        usar(json.loads((Path(_a) / "fontes/medidas.json").read_text("utf8")))


def side_height(p):
    """Altura ao longo da chapa: no lado é a altura, e por cima continua a contar até ao meio do carro."""
    x, y, z = np.moveaxis(p, -1, 0)
    edge = np.interp(x, *np.array(MEDIDAS["ombro"], float).T)
    return z + np.maximum(0, edge - 9 - abs(y))


def build(data, zone, part, pivots, rules, out, slot=None):
    sys.path.insert(0, "")
    from raster import Sheet
    usar(rules.get("medidas", {}))
    M = MEDIDAS
    paint = np.isin(zone, ("corpo", "segunda"))
    rim = zone == "jantes"
    p, n = data[..., :3], data[..., 3:6]
    c, m = p.mean(1), n.mean(1)
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    side = np.where(c[:, 1] < 0, 0, 1)
    label = np.where(side == 0, "esquerda", "direita").astype("U10")
    top = m[:, 2] > .7
    label[top & (c[:, 2] > M["topo"])] = "tejadilho"
    label[np.isin(part, M["pecas_capo"]) & (m[:, 2] > .3) | top & (c[:, 0] > M["capo_x"]) & (c[:, 2] < M["topo"])] = "capo"
    label[(m[:, 0] > .72) & (c[:, 0] > M["frente_x"])] = "frente"
    label[(m[:, 0] < -.68) & (c[:, 0] < M["tras_x"])] = "tras"
    # bocados soltos juntam-se aos vizinhos
    ids = np.flatnonzero(paint)
    key = np.unique((p[ids].reshape(-1, 3) * 20).round().astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3)
    names = ["esquerda", "direita", "tejadilho", "capo", "frente", "tras"]
    number = np.array([names.index(x) for x in label[ids]])
    for _ in range(4):
        votes = np.zeros((key.max() + 1, 6))
        for k in range(3):
            np.add.at(votes, (key[:, k], number), 1)
        total = votes[key].sum(1)
        best = total.argmax(1)
        change = total[np.arange(len(ids)), number] < .34 * total.sum(1)
        number = np.where(change, best, number)
    label[ids] = np.array(names)[number]
    mirror = paint & (zone == "segunda") & np.isin(part, M["pecas_espelho"]) & (abs(c[:, 1]) > M["espelho_y"])
    label[mirror] = np.where(side[mirror] == 0, "espelhoE", "espelhoD")
    wing = paint & (slot == M["asa"]) if M["asa"] else np.zeros(len(data), bool)
    label[wing] = "asa"
    label[rim] = "roda"
    label[~paint & ~rim] = ""
    x, y, z = np.moveaxis(p, -1, 0)
    centre = np.zeros_like(p)
    for w, v in pivots.items():
        centre[part == w] = v
    wheel_side = np.where(centre[..., 1] < 0, -1, 1)
    flat = dict(esquerda=(-x, z), direita=(x, z), capo=(-y, -x), tejadilho=(x, -y), frente=(-y, z), tras=(y, z), espelhoE=(-x - abs(y), z), espelhoD=(x - abs(y), z),
                asa=(y, x), roda=(wheel_side * (x - centre[..., 0]), z - centre[..., 2]))
    height = dict(esquerda=-m[:, 1], direita=m[:, 1])
    order = dict(esquerda=-c[:, 1] + 300 * (m[:, 1] < 0), direita=c[:, 1] + 300 * (m[:, 1] > 0), capo=c[:, 2] + 300 * (m[:, 2] > 0), tejadilho=c[:, 2] + 300 * (m[:, 2] > 0), frente=c[:, 0] + 300 * (m[:, 0] > 0),
                 tras=-c[:, 0] + 300 * (m[:, 0] < 0), espelhoE=abs(c[:, 1]) + 300 * (m[:, 0] + abs(m[:, 1]) > 0), espelhoD=abs(c[:, 1]) + 300 * (m[:, 0] + abs(m[:, 1]) > 0), roda=-c[:, 1] * np.sign(centre[:, 0, 1]))
    order["asa"] = c[:, 2] + 300 * (m[:, 2] > 0)
    flat = {k: v for k, v in flat.items() if (label == k).any()}
    order = {k: v for k, v in order.items() if k in flat}
    box = {}
    for k in flat:
        f = label == k
        u, v = (q[f] for q in flat[k])
        box[k] = (u.min(), v.min(), u.max() - u.min() + GAP, v.max() - v.min() + GAP)
    # lugar de cada bocado, em cm: linhas de alto a baixo
    rows = [["esquerda"], ["direita"], ["tejadilho", "capo"], [k for k in ("tras", "frente", "roda") if k in box]]  # wheels that keep their own look are not drawn
    place, at, wide = {}, 0, 0
    for row in rows:
        left = 0
        for k in row:
            place[k] = (left, at)
            left += box[k][2]
        wide, tall = max(wide, left), max(box[k][3] for k in row)
        at += tall
    # os espelhos cabem por baixo da frente
    under = place["frente"][1] + box["frente"][3]
    place["espelhoE"] = (place["frente"][0], under)
    place["espelhoD"] = (place["frente"][0] + box["espelhoE"][2], under)
    at = max(at, under + box["espelhoE"][3])
    if "asa" in box:  # por baixo do capô
        place["asa"] = (place["capo"][0], place["capo"][1] + box["capo"][3])
        assert place["asa"][1] + box["asa"][3] <= place["tras"][1] + 8, "a asa não cabe"
    scale = min(SIZE / wide, SIZE / at)
    uv = np.zeros((len(data), 3, 2))
    for k in flat:
        f = label == k
        u, v = (q[f] for q in flat[k])
        uv[f, :, 0] = (place[k][0] + u - box[k][0] + GAP / 2) * scale / SIZE
        uv[f, :, 1] = (place[k][1] + box[k][3] - GAP - (v - box[k][1]) + GAP / 2) * scale / SIZE
    assert uv.min() >= 0 and uv.max() <= 1
    print("desenho:", round(scale, 2), "pixels por cm;", {k: tuple(round(float(q)) for q in box[k][2:]) for k in box})

    used = np.flatnonzero(label != "")
    rank = np.zeros(len(data))
    for k in order:
        rank[label == k] = order[k][label == k]
    used = used[np.argsort(rank[used])]
    s = Sheet(uv[used], p[used], n[used], SIZE)
    face = used[np.maximum(s.face, 0)]
    # que quadro serve cada ponto. Depende do sítio e da inclinação da chapa, não do triângulo
    P, N = s.p, s.n
    at_part, at_label = part[face], label[face]
    line = next((np.array(r["acima"], float) for r in rules["zonas"] if "acima" in r), np.array([[-300, 115], [300, 115]]))
    roof = np.interp(P[..., 0], *line.T)
    frame = np.where(P[..., 1] < 0, "esquerda", "direita").astype("U10")
    high = P[..., 2] > roof - 1
    frame[high & (N[..., 2] > .62)] = "tejadilho"
    if M["meio"]:
        frame[frame == "tejadilho"] = np.where(P[..., 1] < 0, "esquerda", "direita")[frame == "tejadilho"]
        inner = (abs(P[..., 1]) < np.interp(P[..., 0], *np.array(M["meio"], float).T)) & (P[..., 2] > np.interp(P[..., 0], *np.array(M["meio_z"], float).T)) & (N[..., 2] > .25)
        frame[inner] = np.where(P[..., 0] > M["capo_x"] - 20, "capo", "tejadilho")[inner]
        frame[at_label == "asa"] = "tejadilho"
    frame[np.isin(at_part, M["pecas_capo"])] = "capo"
    frame[~np.isin(at_part, M["pecas_capo"]) & (N[..., 0] > .62) & (P[..., 0] > M["frente_x"])] = "frente"
    frame[(N[..., 0] < -.6) & (P[..., 0] < M["tras_x"]) & ~(high & (N[..., 2] > .62))] = "tras"
    shelf = np.zeros(frame.shape, bool)
    if M["prateleira"]:  # o que olha para cima no para-choques de trás esticava o desenho dos lados
        x0, wide, z0, z1 = M["prateleira"]
        shelf = (P[..., 0] < x0) & (abs(P[..., 1]) < wide) & (P[..., 2] > z0) & (P[..., 2] < z1)
        frame[shelf] = "tras"
    for a, b in (("espelhoE", "esquerda"), ("espelhoD", "direita"), ("roda", "roda")):
        frame[at_label == a] = b
    X, Y, Z = np.moveaxis(P, -1, 0)
    t = side_height(P)
    pivot = centre[face, 0]
    turn = np.where(pivot[..., 1] < 0, -1, 1)
    where = dict(esquerda=(-X, t), direita=(X, t), capo=(-Y, -X), tejadilho=(Y, X), frente=(-Y, Z), tras=(Y, Z + np.where(shelf, np.maximum(0, X + 230) * .7, 0)), roda=(turn * (X - pivot[..., 0]), Z - pivot[..., 2]))
    U, V, which = np.zeros(X.shape, "f4"), np.zeros(X.shape, "f4"), np.zeros(X.shape, "i1")
    for i, k in enumerate(QUADROS):
        f = frame == k
        U[f], V[f], which[f] = where[k][0][f], where[k][1][f], i
    (out / "fontes").mkdir(exist_ok=True)
    (out / "fontes/medidas.json").write_text(json.dumps(MEDIDAS | dict(quadros=QUADROS), indent=1), "utf8")
    np.savez(out / "fontes/camada.npz", own=s.own, near=np.stack(s.nearest).astype("i2"), p=P.astype("f4"), n=N.astype("f2"), u=U, v=V, quadro=which, asa=(at_label == "asa") & s.own, espelho=np.char.startswith(at_label, "espelho") & s.own)
    np.savez_compressed(out / "fontes/folha.npz", p=p.astype("f4"), n=m.astype("f4"), uv0=data[..., 6:8].astype("f4"), zone=zone, part=part, label=label, uv=uv.astype("f4"))  # para Tools/Atelier/CarBody/skin.py
    print("folha ocupada", round(100 * s.own.mean()), "%")
    return uv
