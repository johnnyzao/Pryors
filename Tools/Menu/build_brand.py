"""Everything that shows the PRYORS icon or logo, rebuilt from the pictures in Assets/Interface/Brand.

python Tools/Menu/build_brand.py          pictures and Build/Windows/Application.ico
python Tools/Menu/build_brand.py --all    the same, plus a test installer in output/pryors-nome

Sources: IconWindows.png (round, every size of the .ico) and LogoLight.png. They are only read here.
"""
import argparse
import io
import struct
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'Assets/Interface/Brand'
OUT = ROOT / 'output/pryors-nome'
SIZES = 16, 24, 32, 48, 64, 128, 256


def pictures():
    logo = Image.open(ART / 'LogoLight.png')
    logo.resize((960, round(logo.height * 960 / logo.width)), Image.LANCZOS).save(ART / 'Installer.png')

    icon = Image.open(ART / 'IconWindows.png').convert('RGBA')
    images = [icon.resize((size, size), Image.LANCZOS) for size in SIZES]
    packed = []
    for image in images:
        data = io.BytesIO()
        image.save(data, 'PNG')
        packed.append(data.getvalue())
    at = 6 + 16 * len(SIZES)
    head = struct.pack('<3H', 0, 1, len(SIZES))
    for size, data in zip(SIZES, packed):
        head += struct.pack('<4B2H2I', size % 256, size % 256, 0, 0, 1, 32, len(data), at)
        at += len(data)
    target = ROOT / 'Build/Windows/Application.ico'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(head + b''.join(packed))

    OUT.mkdir(parents=True, exist_ok=True)
    check = Image.new('RGB', (900, 280), (90, 90, 90))
    for i, image in enumerate(images[:4]):
        check.paste(image, (10 + 215 * i, 10), image)
        large = image.resize((200, 200), Image.NEAREST)
        check.paste(large, (10 + 215 * i, 70), large)
    check.save(OUT / 'icons.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--all', action='store_true')
    everything = parser.parse_args().all
    pictures()
    if everything:
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'Tools/Installer/Build-Installer.ps1'),
                        '-Repository', 'johnnyzao/Pryors-Alpha', '-Output', str(OUT / 'Pryors-Setup.exe')], check=True)
    print('Brand files rebuilt.')
