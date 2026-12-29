"""Repack the project's existing VTD tiles without changing normal handedness."""
from pathlib import Path
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parent
library = root.parents[3] / 'Shared/Materials/Dock07'
tiles = [('steel', (196, 199, 198), 104, 162),
         ('lamp', (72, 81, 85), 130, 45),
         ('rubber', (31, 35, 38), 175, 0),
         ('steel', (139, 148, 151), 127, 175)]
for source, suffix in [('basecolor', 'BaseColor'), ('orm', 'ORM'), ('dx', 'Normal'), ('normal', 'OpenGL')]:
    sheet = Image.new('RGB', (1024, 1024))
    for i, (name, tint, rough, metallic) in enumerate(tiles):
        tile = Image.open(library / name / f'{name}_{source}.png').convert('RGB').resize((512, 512), Image.Resampling.LANCZOS)
        p = np.asarray(tile, dtype=float)
        if source == 'basecolor':
            p += tint - p.mean(axis=(0, 1))
        if source == 'orm':
            p[:, :, 1:] += (rough, metallic) - p[:, :, 1:].mean(axis=(0, 1))
        sheet.paste(Image.fromarray(p.clip(0, 255).astype('uint8')), (512*(i%2), 512*(1-i//2)))
    sheet.save(root / f'Atlas_{suffix}.png')
