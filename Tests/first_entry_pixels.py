"""Check the first-entry captures produced by FirstEntry.ps1, including a cold start."""
import sys
from pathlib import Path

from PIL import Image


def verify(folder):
    width = {"keyboard": 1280, "mouse": 1680}[folder.name]
    offset = (width - 1280) // 2
    counts = {}
    for step in ("empty", "short", "name", "wall"):
        with Image.open(folder / f"{step}.png") as capture:
            if capture.size != (width, 720):
                raise ValueError(f"{step} unexpected viewport {capture.size}")
            grey = capture.convert("L")
            if step == "wall":
                if sum(grey.histogram()[75:]) < width * 20:
                    raise ValueError("The opening still shows a dark screen")
                continue
            button = grey.crop((offset + 520, 418, offset + 760, 474))
            counts[step] = sum(button.histogram()[180:])
    if counts["name"] < max(counts["empty"], counts["short"]) + 80:
        raise ValueError(f"Confirmation missing or still disabled on the valid name frame {counts}")
    print(f"FIRST_ENTRY_PIXELS {folder.name} PASS {counts}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
