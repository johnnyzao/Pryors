"""Bake a single shared paint mask from the library's white road marking."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / "Assets/Maps/PortoGaia/River"


def bake():
    # U goes across the carriageway, V runs back towards town.
    size = 1024
    axis = (np.arange(size, dtype=np.float32) + .5) / size
    x = (axis[None, :] - .5) * 18
    y = axis[:, None] * 13
    rng = np.random.default_rng(413)

    def grain(width, height):
        samples = rng.standard_normal((height, width)).astype('f')
        return np.asarray(Image.fromarray(samples).resize((size, size), Image.Resampling.BICUBIC))

    grit = grain(768, 640)
    patches = grain(156, 68)
    # Two wheel paths either side of each lane centre.
    tracks = np.exp(-((np.abs(np.abs(x) - 4.9) - .81 + .04 * patches) / .32) ** 2)
    along = y - .49 * np.abs(x)
    distance = np.minimum.reduce([np.abs(along - tip) for tip in (1., 4.55, 8.1)])
    edge = np.minimum(.51 - distance, 8.55 - np.abs(x))
    chips = .55 * patches + .72 * grit + .38 * grain(340, 112)
    intact = (edge + .018 * chips > 0) & (chips < 2.45 - 1.36 * tracks)
    source = Image.open(ROOT / "Assets/Shared/Materials/Dock07/white/white_basecolor.png")
    tile = np.asarray(source.convert("RGB").resize((57, 79)), dtype='f')
    pigment = np.tile(tile, (13, 18, 1))[:size, :size]
    light = 1.04 + .028 * grit + .022 * patches - tracks * (.17 + .045 * patches)
    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(pigment * light[:, :, None], 0, 255)
    rgba[:, :, 3] = intact * 255
    return Image.fromarray(rgba)


if __name__ == "__main__":
    bake().save(RIVER / "T_ExitPaint.png")
