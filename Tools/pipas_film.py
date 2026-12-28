"""Encode both silent prints from a directory of 864 untitled PNG frames at 18 fps."""
import argparse
import json
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "Assets/Interface/Fonts/GrenzeGotisch.ttf"


def titles(language):
    source = (ROOT / "Source/Pryors/Visuals/PryorsFilm.h").read_text(encoding="utf8")
    table = (ROOT / "Source/Pryors/Core/PryorsPortuguese.inl").read_text(encoding="utf8")
    translations = dict(re.findall(r'\{TEXT\("(.*?)"\),TEXT\("(.*?)"\)\}', table))
    for index, (first, end, key) in enumerate(re.findall(r'\{(\d+),(\d+),TEXT\("(.*?)"\)\}', source)):
        text = json.loads('"' + (translations[key] if language == "pt" else key) + '"')
        mask = Image.new("L", (1536, 672))
        draw = ImageDraw.Draw(mask)
        lines = text.splitlines()
        portrait = index in (1, 2)
        size = 140 if index == 3 else 112
        for i, line in enumerate(lines):
            font = ImageFont.truetype(str(FONT), (150, 68)[i] if portrait else size)
            font.set_variation_by_axes([500 if portrait and i else 600])
            pos = (176.64 + 4*i, 443.52 + 104*i) if portrait else (768, 336 + (i-(len(lines)-1)/2)*size*1.06)
            draw.text(pos, line, fill=255, font=font, anchor="lm" if portrait else "mm")
        yield int(first), int(end), mask.resize((1024, 448), Image.Resampling.LANCZOS)


def encode(master, output, language):
    cards = list(titles(language))
    if len(cards) != 6:
        raise ValueError("Expected six title cards")
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "rawvideo",
               "-pix_fmt", "gray", "-s", "1024x448", "-r", "18", "-i", "-", "-an", "-vcodec",
               "libx264", "-threads", "3", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output / f"Pipas_{language}.mp4")]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for n in range(864):
            with Image.open(master / f"{n:04}.png") as image:
                frame = image.convert("L").resize((1024, 448), Image.Resampling.LANCZOS)
            for first, end, mask in cards:
                if first <= n < end:
                    opacity = min(1, (n-first+1)/4, (end-n)/4)
                    frame.paste(237, mask=mask.point(lambda x: x*opacity))
            encoder.stdin.write(frame.tobytes())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for lang in ("en", "pt"):
        encode(args.master, args.output, lang)

