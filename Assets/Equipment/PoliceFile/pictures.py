"""Pictures of the police file. python pictures.py  ->  parts/ (for model.py) and T_PoliceFile_*.png (for Unreal)."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = Path(__file__).resolve().parent
O = H / 'parts'
O.mkdir(exist_ok=True)
FONT = str(H.parents[2] / 'Content/Slate/Fonts/BarlowCondensed-Bold.ttf')
BRAND = H.parents[2] / 'Assets/Interface/Brand/LogoDark.png'
K = 50                                  # pixels per centimetre
W, HH = int(26.2 * K), int(34.2 * K)
INK = (27, 26, 30)


def noise(w, h, cells, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    a = 1
    for o in range(octaves):
        n = cells * 2 ** o
        g = r.random((max(2, int(n * h / w)) + 1, n + 1)).astype(np.float32)
        out += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        a *= .5
    out -= out.min()
    return out / out.max()


def card(w, h, seed, worn=True):
    """Manila card, painted: warm patches, fibres, creases and rubbed edges."""
    n = noise(w, h, 4, 5, seed)
    f = noise(w, h, 90, 2, seed + 1)
    lo, hi = np.array((176, 120, 56)), np.array((229, 176, 100))
    p = lo + (hi - lo) * np.clip(.15 + .85 * n + .25 * (f - .5), 0, 1)[..., None]
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]) / K
    p *= (1 - .20 * np.exp(-edge / 1.3))[..., None]
    im = Image.fromarray(np.clip(p, 0, 255).astype(np.uint8))
    if worn:
        lay = Image.new('RGBA', (w, h))
        d = ImageDraw.Draw(lay)
        r = np.random.default_rng(seed + 5)
        for cx, cy, ang, L in ((w * .93, h * .93, -48, 250), (w * .90, h * .95, -52, 190), (w * .05, h * .07, -40, 200),
                               (w * .93, h * .06, 40, 190), (w * .80, h * .62, 18, 170), (w * .18, h * .83, -15, 150)):
            t = np.radians(ang)
            pts = [(cx + np.cos(t) * L * s + r.normal(0, 2.6), cy + np.sin(t) * L * s + r.normal(0, 2.6)) for s in np.linspace(-.5, .5, 14)]
            d.line([(a + 2.5, b + 3) for a, b in pts], fill=(94, 56, 22, 190), width=5, joint='curve')
            d.line(pts, fill=(248, 212, 150, 235), width=4, joint='curve')
        soft = lay.filter(ImageFilter.GaussianBlur(.9))
        im.paste(soft, (0, 0), soft)
        e = np.clip(1 - edge / (.16 + .32 * noise(w, h, 26, 3, seed + 9)), 0, 1)[..., None]
        q = np.asarray(im).astype(float)
        im = Image.fromarray((q + (np.array((250, 218, 160)) - q) * e * .85).astype(np.uint8))
    return im


def ink(base, draw, seed, strength=.94):
    """Rubber stamp: dark ink with small bare spots."""
    m = Image.new('L', base.size)
    draw(ImageDraw.Draw(m))
    n = noise(*base.size, 120, 2, seed)
    g = noise(*base.size, 9, 3, seed + 3)
    a = np.asarray(m) / 255 * strength * np.clip(1.25 - 1.3 * (n > .72) * (g > .45) - .25 * g, 0, 1)
    b = np.asarray(base).astype(float)
    return Image.fromarray((b + (np.array(INK) - b) * a[..., None]).astype(np.uint8))


def stamp(hidden):
    """The icon has black bars. In the game the name of the owner is written there."""
    cx, cy, w, h = W * .5, HH * .80, W * .70, W * .40
    def draw(d):
        t = int(.028 * w)
        d.rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), outline=255, width=t)
        d.rectangle((cx - w / 2, cy - h * .21, cx + w / 2, cy - h * .21 + t * .7), fill=255)
        # The approved PRYORS letters, never typed in a font.
        logo = Image.open(BRAND).convert('RGBA').getchannel('A')
        logo = logo.crop(logo.point(lambda v: 255 * (v > 40)).getbbox())
        f = ImageFont.truetype(FONT, int(h * .215))
        lw = int(w * .46)
        logo = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
        if logo.height > h * .215:
            lw = int(logo.width * h * .215 / logo.height)
            logo = logo.resize((lw, int(h * .215)), Image.LANCZOS)
        gap = w * .03
        x = cx - (lw + gap + d.textlength('POLICE', font=f)) / 2
        d.bitmap((int(x), int(cy - h * .333 - logo.height / 2)), logo, fill=255)
        d.text((x + lw + gap, cy - h * .335), 'POLICE', font=f, fill=255, anchor='lm')
        if hidden:
            d.rectangle((cx - w * .40, cy - h * .08, cx + w * .40, cy + h * .18), fill=255)
            d.rectangle((cx - w * .20, cy + h * .27, cx + w * .20, cy + h * .38), fill=255)
    return draw


def paper(w, h, seed):
    n = noise(w, h, 5, 4, seed)
    return Image.fromarray(np.clip(np.array((238, 231, 213)) * (.90 + .12 * n)[..., None], 0, 255).astype(np.uint8))


# The photograph: a white border and, inside, 4 to 5 like the picture taken in the game.
PW, PH, B = int(11 * K), int(13.6 * K), 22
IW, IH, S = PW - 2 * B, PH - 2 * B, 3
X, Y = IW * S, IH * S


def wall():
    g = Image.new('RGB', (X, Y), (178, 186, 190))
    d = ImageDraw.Draw(g)
    for i in range(8):
        y = Y * (.0625 + .125 * i)
        t = 5 if i % 2 else 9
        d.rectangle((0, y - t / 2, X, y + t / 2), fill=(112, 120, 126))
    return g


def plate(g):
    d = ImageDraw.Draw(g)
    d.rectangle((X * .20, Y * .80, X * .80, Y * .95), fill=(24, 25, 29, 255), outline=(226, 222, 210, 255), width=11)
    for x, l in zip((.27, .41, .62), (.10, .17, .10)):
        d.rectangle((X * x, Y * .855, X * (x + l), Y * .895), fill=(226, 222, 210, 255))
    return g


def bust():
    g = wall()
    d = ImageDraw.Draw(g)
    for c, dx in (((66, 74, 82), -X * .018), ((30, 33, 39), X * .012)):
        x = X * .5 + dx
        d.ellipse((x - X * .185, Y * .13, x + X * .185, Y * .55), fill=c)
        d.polygon([(x - X * .10, Y * .45), (x + X * .10, Y * .45), (x + X * .13, Y * .66), (x - X * .13, Y * .66)], fill=c)
        d.rounded_rectangle((x - X * .40, Y * .62, x + X * .40, Y * 1.3), radius=X * .16, fill=c)
        for s in (-1, 1):
            d.ellipse((x + s * X * .185 - X * .03, Y * .27, x + s * X * .185 + X * .03, Y * .40), fill=c)
    return plate(g)


if __name__ == '__main__':
    base = card(W, HH, 2)
    card(W, HH, 30).save(O / 'back.png')
    card(W, HH, 44, False).save(O / 'inside.png')
    paper(1160, 1560, 9).save(O / 'blank.png')
    ink(base, stamp(True), 52).save(O / 'cover.png')
    mug = Image.new('RGB', (PW, PH), (243, 239, 228))
    mug.paste(bust().resize((IW, IH), Image.LANCZOS), (B, B))
    mug.save(O / 'mug.png')
    # 512 x 1024: the cover without a name on top, the photograph below.
    sheet = Image.new('RGB', (512, 1024), (196, 142, 74))
    sheet.paste(ink(base, stamp(False), 52).resize((512, 668), Image.LANCZOS), (0, 0))
    sheet.paste(mug.resize((256, 316), Image.LANCZOS), (0, 688))
    sheet.save(H / 'T_PoliceFile_Cover.png')
    plate(Image.new('RGBA', (X, Y), (24, 25, 29, 0))).resize((256, 320), Image.LANCZOS).save(H / 'T_PoliceFile_Plate.png')
    # 512 square: everything of the folder that is the same for everybody.
    rest = Image.new('RGB', (512, 512), (158, 92, 36))
    rest.paste(Image.open(O / 'back.png').resize((248, 324), Image.LANCZOS), (4, 4))
    rest.paste(Image.open(O / 'inside.png').resize((248, 324), Image.LANCZOS), (260, 4))
    rest.paste(Image.open(O / 'blank.png').resize((160, 160), Image.LANCZOS), (4, 340))
    for i, c in enumerate(((158, 92, 36), (232, 224, 206), (150, 154, 160))):
        rest.paste(c, (180 + i * 80, 340, 250 + i * 80, 500))
    rest.save(H / 'T_PoliceFile.png')
    print('PICTURES', IW, IH)
