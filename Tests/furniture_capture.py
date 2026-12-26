"""Capture one screenshot requested through a test driver's send callback."""
from pathlib import Path
import time


def capture_shot(folder, who, send, name, sleep=time.sleep, monotonic=time.monotonic):
    folder = Path(folder)
    source = folder / f"{who}.cmd.png"
    source.unlink(missing_ok=True)
    send(who, f"shot {name}")
    until = monotonic() + 20
    while monotonic() < until:
        if source.exists() and source.stat().st_size:
            sleep(.3)
            source.replace(folder / f"{name}.png")
            return
        sleep(.2)
    raise TimeoutError(name)
