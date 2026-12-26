"""Skin do Tartan Mulligan na direção da marca: a carroçaria é a parede da cela a partir-se, com tinta preta molhada a escorrer do tejadilho.

Em cm. No lado esquerdo a frente do carro está em u negativo; no direito, em u positivo. Medidas úteis (guia.py): puxadores entre z 83 e 89,
cavas das rodas até z 66, portas entre z 28 e 92.
"""
from pathlib import Path

import numpy as np

from desenho import Skin

BRAND = Path(__file__).resolve().parents[4] / "Assets/Interface/Brand"
INK, BONE, STEEL, DARK = "#0f0d0c", "#e2dcd0", "#96928a", "#2c2926"
WET, METAL = "#ff0000", "#00ff00"


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Wall(Skin):
    """Desenha a cor e, ao mesmo tempo, a máscara do que é tinta molhada (vermelho) e aço (verde)."""

    def __init__(self, fonts):
        super().__init__(fonts, BONE)
        self.mask = Skin(fonts, "#000000")
        self.mask.defs += [
            f'<filter id="wet" color-interpolation-filters="sRGB"><feColorMatrix values="0 0 0 0 1  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"/></filter>',
            f'<filter id="steel" color-interpolation-filters="sRGB"><feColorMatrix values="0 0 0 0 0  0 0 0 0 1  0 0 0 0 0  0 0 0 1 0"/></filter>',
            # logótipo: letras molhadas, e aço onde o pé de cabra é claro
            f'<filter id="logo" color-interpolation-filters="sRGB"><feColorMatrix values="-3 -3 -3 0 1.6  2 2 2 0 -.55  0 0 0 0 0  0 0 0 1 0"/></filter>']
        self.defs.append('<filter id="blur1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation=".7"/></filter><filter id="blur4" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3.2"/></filter>')

    def ink(self, q, d):
        """Uma mancha de tinta com espessura: sombra na parede, corpo preto."""
        self.raw(q, f'<path d="{d}" transform="translate(.7,.9)" fill="#3a2f26" opacity=".55" filter="url(#blur1)"/><path d="{d}" fill="{INK}"/>')
        self.mask.raw(q, f'<path d="{d}" fill="{WET}"/>')

    def pour(self, q, r, edge, back, long, step=5.0):
        """Tinta que cobre daqui para cima e escorre em fios finos e longos. edge: pontos [u, v] da orla; back: pontos que fecham por cima; long(u) dá o comprimento."""
        us, vs = np.array(edge, "f4").T
        at = lambda x: float(-np.interp(x, us, vs) + .9 * np.sin(x * .21 + us[0]) + .5 * np.sin(x * .73) + .25 * np.sin(x * 2.3))
        d = f"M{us[0]:.2f},{at(us[0]):.2f}"
        u, shine = float(us[0]), []
        while True:
            n = long(u) * float(np.clip(r.exponential(.38), .06, 1))
            w = r.uniform(.55, 1.15) + .02 * n            # os fios longos são um pouco mais grossos
            gap = step * float(np.clip(r.exponential(.8), .22, 2.6))
            a, b = u + gap, u + gap + w
            if b > us[-1] - 1:
                break
            f = min(gap * .45, 1.1)                       # curva curta onde o fio nasce: a orla fica quase direita
            for x in np.arange(u + 1.2, a - f, 1.2):
                d += f"L{x:.2f},{at(x):.2f}"
            m, ya, c = (a + b) / 2, at(a), w * .72
            tip, k = ya + 1.5 + n, w * .3
            d += f"L{a - f:.2f},{at(a - f):.2f}Q{a:.2f},{ya:.2f} {m - k:.2f},{ya + 1.6:.2f}L{m - k * .8:.2f},{tip - c * 3:.2f}"
            d += f"C{m - c:.2f},{tip - c * 1.2:.2f} {m - c * .8:.2f},{tip:.2f} {m:.2f},{tip:.2f}C{m + c * .8:.2f},{tip:.2f} {m + c:.2f},{tip - c * 1.2:.2f} {m + k * .8:.2f},{tip - c * 3:.2f}"
            d += f"L{m + k:.2f},{ya + 1.6:.2f}Q{b:.2f},{at(b):.2f} {b + f * .8:.2f},{at(b + f * .8):.2f}"
            if n > 5:
                shine.append(f'<path d="M{m - k * .3:.2f},{ya + 3:.2f}V{tip - c * 1.4:.2f}" stroke="#8d867c" stroke-width="{w * .12:.2f}" stroke-linecap="round" opacity=".7"/>')
            u = b + f * .8
        for x in np.arange(u + 1.2, us[-1], 1.2):
            d += f"L{x:.2f},{at(x):.2f}"
        d += f"L{us[-1]:.2f},{-vs[-1]:.2f}" + "".join(f"L{a:.2f},{-b:.2f}" for a, b in back) + "Z"
        self.ink(q, d)
        self.raw(q, "".join(shine))

    def crack(self, q, u, v, turn, length, name="crack-a", thick=1.5):
        """Fenda que se lê ao longe. A boca é larga: tem de nascer num buraco ou numa orla da chapa."""
        a = np.radians(turn)
        self.image(q, name, u + np.cos(a) * length / 2, v + np.sin(a) * length / 2, length, length / 3 * thick, turn=turn)

    def days(self, q, r, u, v, tall, groups, light=False, turn=0):
        """Dias contados a riscar: quatro traços e um a atravessar."""
        tone, edge = ("#d8d0c2", "#000") if light else ("#1c1714", "#fbf6ea")
        g = [f'<g transform="translate({u},{-v}) rotate({-turn})">']
        for i in range(groups):
            x0 = i * tall * 1.25
            lines = [(x0 + k * tall * .22 + r.normal(0, .2), -tall / 2 + r.normal(0, .5), x0 + k * tall * .22 + r.normal(0, .35), tall / 2 + r.normal(0, .5)) for k in range(4)]
            lines.append((x0 - tall * .2, tall * .32, x0 + tall * .86, -tall * .34))
            for a, b, c, e in lines:
                w = tall * r.uniform(.055, .08)
                g.append(f'<path d="M{a + .3:.2f},{b:.2f}L{c + .3:.2f},{e:.2f}" stroke="{edge}" stroke-width="{w * .8:.2f}" opacity=".7"/>')
                g.append(f'<polygon points="{a - w / 2:.2f},{b:.2f} {a + w / 2:.2f},{b:.2f} {c + w * .2:.2f},{e:.2f} {c - w * .2:.2f},{e:.2f}" fill="{tone}"/>')
        self.raw(q, "".join(g) + "</g>")
        if light:  # aqui a tinta foi raspada
            self.mask.raw(q, "".join(g).replace(tone, "#000").replace(edge, "#000") + "</g>")

    def art_steel(self, q, name, *a, masked=True, **k):
        self.image(q, name, *a, **k)
        if masked:
            self.mask.image(q, name, *a, extra='filter="url(#steel)"', **k)

    def dust(self, q, r, u, v, size, turn=0):
        """Pó de impressões digitais: mancha cinzenta e uma impressão."""
        self.raw(q, f'<ellipse cx="{u}" cy="{-v}" rx="{size * .8}" ry="{size * .66}" fill="#4a453f" opacity=".38" filter="url(#blur4)" transform="rotate({-turn} {u} {-v})"/>')
        for _ in range(26):
            a, d = r.uniform(0, 6.28), size * r.uniform(.4, 1.25)
            self.disc(q, round(u + np.cos(a) * d, 2), round(v + np.sin(a) * d * .8, 2), round(r.uniform(.08, .28), 2), "#2a2622")
        self.image(q, "print", u, v, size, turn=turn, keyed=False, extra='style="mix-blend-mode:multiply" opacity=".85"')

    def logo(self, q, u, v, w):
        h = w * 672 / 1572
        ref = f'href="{(BRAND / "LogoDark.png").as_uri()}" x="{u - w / 2}" y="{-v - h / 2}" width="{w}" height="{h}"'
        self.raw(q, f'<image {ref}/>')
        self.mask.raw(q, f'<image {ref} filter="url(#logo)"/>')

    def stencil(self, q, u, v, words, size, width):
        self.text(q, u, v, words, size, "#2a2420", "bc", width=width, extra='opacity=".88"')


def breakout(fonts):
    k = Wall(fonts)
    r = np.random.default_rng(26)
    W, H = 370, 123.3
    for q, s, name in (("esquerda", -1, "side-left"), ("direita", 1, "side-right")):
        for i in (-1, 1):
            k.image(q, name, i * (W - .5), 72, W, H, flip=True, keyed=False)
        k.rect(q, 0, 180, 440, 100, BONE)
        k.image(q, name, 0, 72, W, H, keyed=False)
        # fendas: nascem nos buracos e passam por cima e por baixo do nome
        for c in ([(-126, 78, 6, 56, "crack-a"), (-96, 34, -9, 50, "crack-b"), (124, 80, 184, 46, "crack-b"), (101, 44, 170, 34, "crack-a")] if s < 0 else
                  [(106, 77, 175, 44, "crack-a"), (95, 34, 189, 50, "crack-b"), (-101, 44, -6, 36, "crack-a"), (-116, 63, 28, 40, "crack-b")]):
            k.crack(q, *c)
        k.logo(q, s * -1, 53.5, 150)
        # riscos, pó e marcas do pé de cabra junto às portas
        k.dust(q, r, s * -92, 73, 17, 14 * s)
        k.art_steel(q, "pry", s * 82, 66, 19, turn=-20 if s < 0 else 30, masked=False)
        # tinta: vem do tejadilho pelo pilar de trás e da base do para-brisas pelo guarda-lamas
        rear = sorted([(s * -122, 104), (s * -150, 100), (s * -196, 96)])
        k.pour(q, r, rear, [(rear[-1][0], 230), (rear[0][0], 230)], lambda u: 44)
        front = sorted([(s * 82, 97), (s * 104, 91), (s * 126, 88), (s * 175, 84)])
        k.pour(q, r, front, [(front[-1][0], 230), (front[0][0], 230)], lambda u, s=s: 34 * float(np.interp(s * u, [82, 100, 175], [.8, 1, .3])))
        belt = sorted([(s * -122, 98), (s * -20, 94.5), (s * 84, 91)])
        k.pour(q, r, belt, [(belt[-1][0], 230), (belt[0][0], 230)], lambda u: 7 if abs(u) < 80 else 40, 7)
        k.disc(q, s * 60, 100, 11, INK), k.mask.disc(q, s * 60, 100, 11, WET)
        k.days(q, r, 138 if s < 0 else -164, 122, 11, 2, light=True, turn=4 * s)

    c = "capo"
    k.image(c, "hood", 0, -157, 162, 128, keyed=False)
    k.rect(c, 0, -60, 180, 72, INK)
    for u, v, turn, n in ((-50, -148, 200, "crack-a"), (52, -140, 12, "crack-b"), (-46, -128, 150, "crack-b"), (50, -168, -22, "crack-a")):
        k.crack(c, u, v, turn, 34, n)
    k.pour(c, r, [(-90, -112), (-60, -116), (0, -121), (60, -116), (90, -112)], [(90, -40), (-90, -40)], lambda u: 26 + abs(u) * .42, 6)

    t = "tejadilho"
    # parede à vista à frente, atrás e numa falha; o resto é uma poça de tinta que transborda para os lados
    k.image(t, "rear", 0, 8, 190, 95, keyed=False)
    k.image(t, "rear", 0, -170, 190, 95, turn=180, keyed=False)
    k.rect(t, 0, -82, 170, 86, INK), k.mask.rect(t, 0, -82, 170, 86, WET)
    k.crack(t, -30, 37, -75, 44), k.crack(t, 36, 36, -108, 40, "crack-b")
    k.crack(t, -34, -178, 68, 48, "crack-b"), k.crack(t, 38, -178, 104, 44)
    # a tinta corre para trás com o carro em andamento, e à frente acaba em língua
    k.pour(t, r, [(-90, -128), (-40, -133), (10, -124), (50, -131), (90, -126)], [(90, -60), (-90, -60)], lambda u: 42, 4.5)
    a, b = len(k.art[t]), len(k.mask.art[t])
    k.pour(t, r, [(-90, -4), (-30, 5), (12, -6), (50, 4), (90, -2)], [(90, 60), (-90, 60)], lambda u: 34, 4.5)
    for art, n in ((k.art[t], a), (k.mask.art[t], b)):  # a mesma tinta, a correr para a frente
        art[n:] = ['<g transform="scale(1,-1)">', *art[n:], "</g>"]
    k.rect(t, 0, 80, 180, 82, INK), k.mask.rect(t, 0, 80, 180, 82, WET)  # pilares do para-brisas
    for s in (-1, 1):  # calhas dos lados, por onde a tinta cai
        x = " ".join(f"L{s * (54 + 2.4 * np.sin(v * .13 + s) + 1.3 * np.sin(v * .37)):.1f},{-v}" for v in range(60, -186, -3))
        k.ink(t, f"M{s * 90},-60{x}L{s * 90},185Z")
    k.raw(t, '<g transform="translate(5,62) rotate(-13)"><rect x="-7" y="-92" width="17" height="184" rx="6" fill="#000" opacity=".75" filter="url(#blur4)"/></g>')
    k.art_steel(t, "crowbar", 0, -64, 84, 190, turn=13)
    k.days(t, r, -44, -52, 14, 2, light=True, turn=3)
    k.days(t, r, -44, -70, 14, 2, light=True, turn=-2)
    k.days(t, r, 22, -92, 14, 2, light=True, turn=-4)

    f = "frente"
    k.image(f, "rear", 0, 48, 200, 100, flip=True, keyed=False)
    k.crack(f, -82, 50, 6, 44), k.crack(f, 82, 53, 186, 44, "crack-b")
    k.rect(f, 0, 21, 200, 9, INK), k.mask.rect(f, 0, 21, 200, 9, WET)
    k.disc(f, 0, 63.5, 9, INK), k.mask.disc(f, 0, 63.5, 9, WET)

    b = "tras"
    k.image(b, "rear", 0, 72, 200, 106, keyed=False)
    k.crack(b, -80, 73, -8, 42, "crack-b"), k.crack(b, 80, 73, 188, 40)
    k.art_steel(b, "pry", 30, 67, 25, turn=18, masked=False)
    k.dust(b, r, -26, 74, 18, 16)
    k.stencil(b, 51, 51, "CASE 0417-26", 7, 34)
    k.pour(b, r, [(-95, 97), (-50, 92), (0, 88), (50, 92), (95, 97)], [(95, 145), (-95, 145)], lambda u: 34 if abs(u) > 34 else 15, 6)

    k.rect("roda", 0, 0, 60, 60, DARK), k.mask.rect("roda", 0, 0, 60, 60, METAL)
    k.disc("roda", 0, 0, 24.2, "none", f'stroke="{STEEL}" stroke-width="3"')
    for i in range(10):
        a = np.radians(90 + 36 * i)
        k.raw("roda", f'<path d="M{5 * np.cos(a):.2f},{-5 * np.sin(a):.2f}L{23 * np.cos(a):.2f},{-23 * np.sin(a):.2f}" stroke="{STEEL}" stroke-width="1.5" opacity=".8"/>')

    def finish(g, colour, rough):
        wet, steel = np.clip(g.mask[..., 0], 0, 1), np.clip(g.mask[..., 1], 0, 1)
        grain = g.noise(6, 4)
        mirror = (np.abs(g.p[..., 1]) > 88) & (g.p[..., 2] > 90) & (np.abs(g.p[..., 0]) < 85)  # espelhos todos em tinta
        wet, steel = np.where(mirror, 1, wet), np.where(mirror, 0, steel)
        colour = np.where(mirror[..., None], np.array((15, 13, 12), "f4") / 255, colour)
        wall = colour * (.93 + .14 * grain[..., None])
        out = wall * (1 - wet[..., None]) + colour * wet[..., None]
        out = np.where(steel[..., None] > .5, colour * 1.05, out)
        rough = .86 - .02 * grain
        rough = rough * (1 - wet) + .13 * wet
        rough = np.where(steel > .3, .42 + .16 * grain, rough)
        return out, rough, steel * np.where(g.quadro == 6, 1, .55)  # todo em metal, o céu apagava-lhe o desenho
    return k, finish


SKINS = {"breakout": breakout}
