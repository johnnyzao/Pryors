"""Mostra a chapa pintável em cada quadro, com uma grelha de 20 cm: python -B guia.py <pasta-skins> <saida.png>"""
import sys, numpy as np
from PIL import Image, ImageDraw
from camada import QUADROS
d = np.load(sys.argv[1] + "/fontes/camada.npz"); K = 3
own, u, v, q, n = (d[k] for k in ("own", "u", "v", "quadro", "n"))
tiles = []
for i, (k, (a, b, c, e)) in enumerate(QUADROS.items()):
    im = np.full(((e - c) * K, (b - a) * K), 40, "u1")
    f = own & (q == i)
    x, y = ((u[f] - a) * K).astype(int), ((e - v[f]) * K).astype(int)
    ok = (x >= 0) & (x < im.shape[1]) & (y >= 0) & (y < im.shape[0])
    im[y[ok], x[ok]] = (130 + 120 * np.abs(n[f][ok, {4: 0, 5: 0, 2: 2, 3: 2}.get(i, 1)])).astype("u1")
    print(k, "fora do quadro", int((~ok).sum()))
    im = Image.fromarray(im).convert("RGB"); g = ImageDraw.Draw(im)
    for s in range(-260, 280, 20):
        if a <= s <= b: g.line([((s - a) * K, 0), ((s - a) * K, 9999)], fill=(255, 0, 0) if s == 0 else (90, 60, 160)); g.text(((s - a) * K + 2, 0), str(s), fill="yellow")
        if c <= s <= e: g.line([(0, (e - s) * K), (9999, (e - s) * K)], fill=(90, 60, 160)); g.text((0, (e - s) * K), str(s), fill="yellow")
    tiles.append(im)
# lados em cima; os outros em fila, com o espaço que cada quadro precisar
G = 12; rows = tiles[:2], tiles[2:]
out = Image.new("RGB", (max(sum(t.width + G for t in r) for r in rows), sum(max(t.height for t in r) + G for r in rows)))
y = 0
for r in rows:
    x = 0
    for t in r: out.paste(t, (x, y)); x += t.width + G
    y += max(t.height for t in r) + G
out.save(sys.argv[2])
