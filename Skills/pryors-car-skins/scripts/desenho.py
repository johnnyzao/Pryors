"""Ferramentas para desenhar skins em centímetros do carro e assentá-las na folha de textura. Os desenhos de cada carro estão em <pasta>-skins/fontes/skins.py.

python -B desenho.py <pasta-skins> [skins...]
Cada quadro é desenhado em vetor pelo Chrome e depois lido ponto a ponto pela camada do carro (camada.npz).
Escreve <skin>.png (cor) e <skin>-acabamento.png (vermelho: rugosidade; verde: aço).
"""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image

from camada import QUADROS

RES = 8  # pixels por cm nos quadros
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
WIDE = 5300
PLACES, _x, _y, _h = {}, 0, 0, 0
for _k, (_a, _b, _c, _d) in QUADROS.items():
    _w, _t = (_b - _a) * RES, (_d - _c) * RES
    if _x + _w > WIDE:
        _x, _y, _h = 0, _y + _h, 0
    PLACES[_k] = (_x, _y)
    _x, _h = _x + _w, max(_h, _t)
TALL = _y + _h


class Skin:
    """Coordenadas em cm: u para a direita de quem olha, v para cima. Nos lados, f() e forward() contam a partir da frente do carro."""

    mask = None  # outra Skin, a preto: vermelho = tinta molhada, verde = aço. Chega a finish() em g.mask

    def __init__(self, fonts, colour):
        self.fonts, self.colour, self.art, self.defs = fonts, colour, {k: [] for k in QUADROS}, []

    def raw(self, k, svg):
        self.art[k].append(svg)

    def poly(self, k, points, fill, extra=""):
        self.raw(k, f'<polygon points="{" ".join(f"{u:.2f},{-v:.2f}" for u, v in points)}" fill="{fill}" {extra}/>')

    def rect(self, k, u, v, w, h, fill, extra=""):
        self.raw(k, f'<rect x="{u - w / 2:.2f}" y="{-v - h / 2:.2f}" width="{w}" height="{h}" fill="{fill}" {extra}/>')

    def disc(self, k, u, v, r, fill, extra=""):
        self.raw(k, f'<circle cx="{u}" cy="{-v}" r="{r}" fill="{fill}" {extra}/>')

    def text(self, k, u, v, words, size, fill, font="ab", turn=0, skew=0, anchor="middle", extra="", width=None):
        fit = f'textLength="{width}" lengthAdjust="spacingAndGlyphs"' if width else ""
        self.raw(k, f'<text transform="translate({u},{-v}) rotate({-turn}) skewX({-skew})" font-family="{font}" font-size="{size}" text-anchor="{anchor}" dominant-baseline="central" fill="{fill}" {fit} {extra}>{words}</text>')

    def image(self, k, name, u, v, w, h=None, turn=0, flip=False, extra="", keyed=True):
        file = cut(self.fonts / f"{name}.png") if keyed else self.fonts / f"{name}.png"
        a, b = Image.open(file).size
        h = h or w * b / a
        self.raw(k, f'<image href="{file.as_uri()}" transform="translate({u},{-v}) rotate({-turn}) scale({-1 if flip else 1},1)" x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" preserveAspectRatio="none" {extra}/>')

    def sides(self):
        """(quadro, sentido, o que já foi desenhado para a frente fica virado para a frente)"""
        return (("esquerda", -1), ("direita", 1))

    def page(self):
        out = [f'''<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:ab;src:url({(self.fonts / "archivo-black.woff2").as_uri()})}}
@font-face{{font-family:bc;src:url({(self.fonts / "BarlowCondensed-Bold.ttf").as_uri()})}}
@font-face{{font-family:bg;src:url({(self.fonts / "bricolage-grotesque.woff2").as_uri()});font-weight:200 800}}
body{{margin:0;background:{self.colour}}}svg{{position:absolute;overflow:hidden}}</style><svg width="0" height="0"><defs>{"".join(self.defs)}</defs></svg>''']
        for k, (a, b, c, d) in QUADROS.items():
            x, y = PLACES[k]
            out.append(f'<svg style="left:{x}px;top:{y}px" width="{(b - a) * RES}" height="{(d - c) * RES}" viewBox="{a} {-d} {b - a} {d - c}"><rect x="{a}" y="{-d}" width="{b - a}" height="{d - c}" fill="{self.colour}"/>{"".join(self.art[k])}</svg>')
        return "".join(out)


def cut(file):
    """Tira o fundo liso de uma ilustração e limpa a cor que ele deixa na orla."""
    out = file.parent / "recortes" / file.name
    if out.exists() and out.stat().st_mtime > file.stat().st_mtime:
        return out
    out.parent.mkdir(exist_ok=True)
    im = np.asarray(Image.open(file).convert("RGB")).astype("f4")
    edge = np.concatenate([im[:12].reshape(-1, 3), im[-12:].reshape(-1, 3), im[:, :12].reshape(-1, 3), im[:, -12:].reshape(-1, 3)])
    key = np.median(edge, axis=0)
    a = np.clip((np.linalg.norm(im - key, axis=2) - 38) / 75, 0, 1)
    clean = np.clip((im - (1 - a[..., None]) * key) / np.maximum(a[..., None], .05), 0, 255)
    if key[1] > 200 and max(key[0], key[2]) < 90:  # fundo verde: tira o reflexo verde das orlas finas
        clean[..., 1] = np.minimum(clean[..., 1], np.maximum(clean[..., 0], clean[..., 2]))
    Image.fromarray(np.dstack([clean, a * 255]).astype("u1")).save(out)
    return out


def shoot(skin, name):
    with tempfile.TemporaryDirectory() as t:
        page, shot = Path(t) / "p.html", Path(t) / "s.png"
        page.write_text(skin.page(), "utf8")
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={t}/u", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=1", f"--window-size={WIDE},{TALL}",
                        "--virtual-time-budget=6000", f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=90)
        return cv2.cvtColor(cv2.imread(str(shot)), cv2.COLOR_BGR2RGB)


class Ground:
    """O que é preciso para sujar e gastar a pintura no sítio certo do carro."""

    def __init__(self, folder):
        d = np.load(folder / "fontes/camada.npz")
        self.own, self.near, self.p, self.n, self.u, self.v, self.quadro = (d[k] for k in ("own", "near", "p", "n", "u", "v", "quadro"))
        self.p, self.n = self.p.astype("f4"), self.n.astype("f4")

    def noise(self, size, seed, depth=4):
        """Ruído no espaço do carro, de 0 a 1, por isso não tem cortes entre peças."""
        r, total, weight = np.random.default_rng(seed), 0, 0
        for o in range(depth):
            box = r.random((32, 32, 32)).astype("f4")
            q = self.p[self.own] / size * 2 ** o + r.random(3) * 32
            i = np.floor(q).astype(int)
            f = q - i
            f = f * f * (3 - 2 * f)
            value = 0
            for a in (0, 1):
                for b in (0, 1):
                    for c in (0, 1):
                        w = np.where(a, f[:, 0], 1 - f[:, 0]) * np.where(b, f[:, 1], 1 - f[:, 1]) * np.where(c, f[:, 2], 1 - f[:, 2])
                        value = value + w * box[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]
            total, weight = total + value * .5 ** o, weight + .5 ** o
        out = np.zeros(self.own.shape, "f4")
        out[self.own] = total / weight
        return out


def settle(folder, name, sheet, finish, mask=None):
    g = Ground(folder)
    sheet = cv2.GaussianBlur(sheet, (0, 0), .75)
    mx, my = np.zeros(g.u.shape, "f4"), np.zeros(g.u.shape, "f4")
    for i, (k, (a, b, c, d)) in enumerate(QUADROS.items()):
        f = g.own & (g.quadro == i)
        x, y = PLACES[k]
        mx[f] = x + np.clip((g.u[f] - a) * RES, 1, (b - a) * RES - 2)
        my[f] = y + np.clip((d - g.v[f]) * RES, 1, (d - c) * RES - 2)
    colour = cv2.remap(sheet, mx, my, cv2.INTER_LINEAR).astype("f4") / 255
    g.mask = None if mask is None else cv2.remap(cv2.GaussianBlur(mask, (0, 0), .75), mx, my, cv2.INTER_LINEAR).astype("f4") / 255
    rough = np.full(g.own.shape, .38, "f4")
    out = finish(g, colour, rough)
    colour, rough = out[:2]
    metal = out[2] if len(out) > 2 else np.zeros(g.own.shape, "f4")
    ny, nx = g.near
    colour, rough = colour[ny, nx], np.dstack([rough, metal, 0 * rough])[ny, nx]
    Image.fromarray((np.clip(colour, 0, 1) * 255).round().astype("u1")).save(folder / f"{name}.png")
    Image.fromarray((np.clip(rough, 0, 1) * 255).round().astype("u1")).save(folder / f"{name}-acabamento.png")


def main():
    folder = Path(sys.argv[1]).resolve()
    spec = importlib.util.spec_from_file_location("skins", folder / "fontes/skins.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def one(name):
        skin, finish = module.SKINS[name](folder / "fontes")
        with ThreadPoolExecutor(2) as two:
            mask = two.submit(shoot, skin.mask, name) if skin.mask else None
            sheet = shoot(skin, name)
            mask = mask and mask.result()
        (folder / "fontes/quadros").mkdir(exist_ok=True)
        small = cv2.resize(sheet, None, fx=.4, fy=.4, interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(folder / f"fontes/quadros/{name}.jpg"), small[..., ::-1])
        settle(folder, name, sheet, finish, mask)
        return name
    with ThreadPoolExecutor(3) as pool:
        for name in pool.map(one, sys.argv[2:] or module.SKINS):
            print("feita", name, flush=True)


if __name__ == "__main__":
    main()
