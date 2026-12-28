"""The newspaper resting on the police bench, with the layout of the open page.  python news.py  ->  T_FileNews.png
Places come from Newspaper() in PryorsPoliceFile.cpp, on a sheet of 2048 by 1400. No invented players, reports or balances.
The holes are cut in the alpha of the picture, which stays as it is."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parent
R = H.parents[4]
S, W, HH = 2, 2048, 1400
INK, LINE, SOFT = (0x15, 0x16, 0x1A), (0x88,) * 3, (0x3B, 0x3D, 0x44)
FACES = dict(name='GrenzeGotisch-Bold.ttf', label='BarlowCondensed-Bold.ttf')
im = Image.new('RGB', (W * S, HH * S), 'white')
d = ImageDraw.Draw(im)


def font(face, px): return ImageFont.truetype(str(R / 'Content/Slate/Fonts' / FACES[face]), round(px * S))


def wide(text, face, px): return font(face, px).getlength(text) / S


def words(text, x, y, face, px, colour=INK, align=0):
    d.text((x * S - wide(text, face, px) * S * align, y * S), text, font=font(face, px), fill=colour, anchor='ls')


def box(x, y, w, h, colour=INK, mark=None):
    if not mark: return d.rectangle((x * S, y * S, (x + w) * S - 1, (y + h) * S - 1), fill=colour)
    paint = Image.open(R / f'Assets/Interface/Menu/Ink/T_Ink{mark}.png').getchannel('A').resize((round(w * S), round(h * S)), Image.LANCZOS)
    im.paste(colour, (round(x * S), round(y * S)), paint)


# The approved letters stand between the two words, never typed in a font.
logo = Image.open(R / 'Assets/Interface/Brand/LogoDark.png').convert('RGBA')
logo = logo.crop(logo.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox())
high, gap, size, base = 188, 46, 236, 168
long, x = high * logo.width / logo.height, 48 + wide('The', 'name', size) + gap
logo = logo.resize((round(long * S), round(high * S)), Image.LANCZOS)
words('The', 48, base, 'name', size)
im.paste(logo, (round(x * S), round((109 - high / 2) * S)), logo)
words('Post', x + long + gap, base, 'name', size)
box(1552, 25, 466, 153, mark='Brush')
words('LATEST EDITION', 1785, 93, 'label', 60, 'white', .5)
words('PORTO · GAIA', 1785, 145, 'label', 46, 'white', .5)
box(48, 212, 1952, 8)
box(48, 1348, 1952, 7)
box(26, 242, 956, 302, mark='Paint')
words('Most wanted', 504, 356, 'name', 140, 'white', .5)
# The police wall with nobody in front of it, in halftone dots at 45 degrees.
left, top, w, h = 228, 392, 552, 690
box(left - 9, top - 9, w + 18, h + 18)
yy, xx = np.mgrid[:h * S, :w * S]
tone = .80 - .16 * ((xx / (w * S) - .5) ** 2 * 2 + (yy / (h * S) - .35) ** 2)
for i in range(8): tone[abs(yy - h * S * (.0625 + .125 * i)) < (3 if i % 2 else 5)] = .42
step = 4.5 * S * np.sqrt(2) / np.pi
dots = np.clip((tone - (.5 + .25 * (np.cos((xx + yy) / step) + np.cos((xx - yy) / step)))) * 5 + .5, 0, 1)[..., None]
im.paste(Image.fromarray((np.array(INK) * (1 - dots) + 255 * dots).astype('u1')), (left * S, top * S))
box(1002, 252, 4, 1064)
box(1029, 236, 991, 157, mark='Brush')
words('Top 10', 1100, 344, 'name', 134, 'white')
words('BALANCE', 1945, 340, 'label', 60, 'white', 1)
for i in range(10):
    y = 465 + 92 * i
    if i: box(1058, y - 66, 926, 2, LINE)
    words(str(i + 1), 1115, y, 'label', 54, SOFT, 1)
page = im.resize((1024, 1024), Image.LANCZOS).convert('RGBA')
page.putalpha(Image.open(H / 'T_FileNews.png').getchannel('A'))
page.save(H / 'T_FileNews.png')
print('NEWS', page.size)
