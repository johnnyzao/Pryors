"""Icon of the police file, after model.py -- icon.
python icon.py paint     painted finish -> Originals/Police file.png of the V3 inventory artwork. Then run its build.cjs.
python icon.py fit       where the photograph falls in the finished icon, and T_PoliceFile_Top.png, what lies over it."""
import json, subprocess, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
H = Path(__file__).resolve().parent
V3 = H.parents[1] / 'Interface/Inventory/V3'


def paint():
    im = np.asarray(Image.open(H / 'parts/render.png').convert('RGBA'))
    a, rgb = im[..., 3], im[..., :3].copy()
    rgb[a == 0] = (120, 80, 40)
    p = cv2.edgePreservingFilter(rgb[..., ::-1].copy(), flags=1, sigma_s=9, sigma_r=.18)[..., ::-1].astype(float)
    q = p + .75 * (p - cv2.GaussianBlur(p, (0, 0), 2.0)) + .35 * (p - cv2.GaussianBlur(p, (0, 0), 12))
    q = 255 * np.clip(q / 255, 0, 1) ** 1.12
    l = q.mean(2, keepdims=True)
    q = np.clip(l + (q - l) * .90 + 6, 0, 255).astype(np.uint8)
    box = Image.fromarray(a).point(lambda v: 255 * (v > 8)).getbbox()
    Image.fromarray(np.dstack([q, a])).crop(box).save(V3 / 'Originals/Police file.png')
    # The same outline, so the V3 border and shadow move both pictures alike.
    place = cv2.imread(str(H / 'parts/place.png'), cv2.IMREAD_UNCHANGED)[..., 2::-1]
    Image.fromarray(np.dstack([(place / 257).round().astype(np.uint8), a])).crop(box).save(H / 'parts/place8.png')
    print('PAINTED', box)


def fit():
    script = ("const sharp=require('sharp'),{shadow}=require(process.argv[2]);(async()=>{"
              "const {data,info}=await sharp(process.argv[1]).resize(432,432,{fit:'inside'}).png().toBuffer({resolveWithObject:true});"
              "const {input}=await shadow(data,info,'place');const t=await sharp(input).trim({threshold:4}).png().toBuffer();"
              "await sharp(t).resize(256,256,{fit:'contain',background:'#00000000'}).png().toFile(process.argv[3])})()")
    subprocess.run(['node', '-e', script, str(H / 'parts/place8.png'), str(V3 / 'shadow.cjs'), str(H / 'parts/place256.png')], check=True)
    p = np.asarray(Image.open(H / 'parts/place256.png').convert('RGBA')).astype(float)
    icon = np.asarray(Image.open(V3 / 'Textures/T_Field_138.png').convert('RGBA'))
    assert abs(p[..., 3] - icon[..., 3]).max() <= 2, 'the two outlines differ'
    # Away from the edges, where the resizing mixes the photograph with its surroundings.
    y, x = np.nonzero(cv2.erode((p[..., 2] > 253).astype(np.uint8), np.ones((9, 9), np.uint8)))
    u, v = p[y, x, 0] / 255, 1 - p[y, x, 1] / 255
    A = np.c_[u, v, np.ones(len(u))]
    fx, fy = (np.linalg.lstsq(A, t + .5, rcond=None)[0] for t in (x, y))
    off = np.hypot(A @ fx - x - .5, A @ fy - y - .5).max()
    assert off < 1.6, off
    # The picture without its white border, clockwise from the top left corner.
    inside = [(a, b) for a, b in ((.04, 22 / 680), (.96, 22 / 680), (.96, 1 - 22 / 680), (.04, 1 - 22 / 680))]
    corners = [[round(float(np.dot(f, (a, b, 1))), 2) for f in (fx, fy)] for a, b in inside]
    mask = p[..., 2] / 255
    near = np.zeros((256, 256), np.uint8)
    cv2.fillConvexPoly(near, np.array(corners).round().astype(np.int32), 1)
    near = cv2.dilate(near, np.ones((5, 5), np.uint8))
    top = icon.copy()
    top[..., 3] = np.where(near > 0, 255 * (1 - mask), 0).round()
    Image.fromarray(top).save(H / 'T_PoliceFile_Top.png')
    json.dump(dict(corners=corners, residual=round(float(off), 2)), open(H / 'place.json', 'w'), indent=1)
    print('FIT', corners, off)


paint() if sys.argv[1] == 'paint' else fit()
