"""Check the real TestZone jeweller in a private Development process with native input and captures."""
import hashlib
import uuid

from PIL import Image

import heist_network as h
import open_bay as bay


def run():
    h.bay = bay
    root = bay.OUTPUT / "PurpleJewellerXL"
    root.mkdir(exist_ok=True, parents=True)
    bay.folder = root / ("visit-" + uuid.uuid4().hex[:12])
    bay.folder.mkdir()
    print("TestZone jeweller", bay.folder, flush=True)
    h.start_checked("zone", "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0",
                    "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite",
                    f"-PurpleJewellerCapture={bay.folder.as_posix()}", render=True)
    game = bay.sessions["zone"]
    try:
        binary = getattr(game, "pryors_module", bay.args.executable)
        with binary.open("rb") as stream:
            print(binary.name, hashlib.file_digest(stream, "sha256").hexdigest(), flush=True)
        code = game.wait(timeout=420)
    finally:
        if game.poll() is None:
            game.terminate()
            game.wait(timeout=30)
    h.check(code == 0, "Unreal exit code", code)
    verify(bay.folder)


def verify_windows(folder):
    # Identical camera on both sides of each transfer. Only the glass and taken pieces should change.
    for a, b in (("display", "taken"), ("bench", "empty")):
        with Image.open(folder / f"{a}.png") as before, Image.open(folder / f"{b}.png") as after:
            h.check(before.size == after.size == (1152, 720), "Unexpected capture size", before.size)
            changed = sum(abs(i-j) > 24 for i, j in zip(before.convert("L").get_flattened_data(),
                                                       after.convert("L").get_flattened_data()))
            h.check(changed > 100, "Stock did not change", a, b, changed)
    with Image.open(folder / "front.png") as front:
        for x in (216, 350, 480, 690, 820, 960):
            region = front.crop((x-40, 390, x+40, 480)).convert("RGB")
            h.check(sum(max(rgb)-min(rgb)>20 for rgb in region.get_flattened_data()) > 180,
                    "Opaque shop window", x)


def verify(folder):
    log = (folder / "zone.log").read_text(encoding="utf-8-sig", errors="replace")
    events = [line for line in log.splitlines() if "PURPLE_JEWELLER " in line]
    print(*events, sep="\n", flush=True)
    # Match Unreal packages, not files under the temporary user directory of the same name.
    errors = [line for line in log.splitlines() if "/Game/Pryors/Environments/PurpleJeweller/" in line and any(
        p in line.lower() for p in ("failed", "error:", "missing usage flag", "default material will be used"))]
    h.check(not errors, "Shop assets", errors[:8])
    for line in log.splitlines():
        if "M_ShopGlass." in line and "Warning:" in line:
            print("Shared glass", line, flush=True)
    h.check("Fatal error:" not in log and "Ensure condition failed" not in log, "Unreal error", folder)
    h.check("PURPLE_JEWELLER PASS " in log and "LogExit: Exiting." in log, "Incomplete visit", folder)
    for name in ("front", "locked", "shop", "counter", "bench", "empty", "display", "taken", "wall", "vault"):
        path = folder / f"{name}.png"
        with path.open("rb") as stream:
            h.check(stream.read(8) == b"\x89PNG\r\n\x1a\n" and path.stat().st_size > 1024, "Missing shot", path)
    h.check("furniture=40 cases=26 contents=142" in log and "reachable=123" in log and
            "ring=1 remaining=3" in log and "gold=1 remaining=3" in log and log.count(" taken=1") >= 8, "Missing loot checks")
    verify_windows(folder)
    print("PASS TestZone purple key, entrance, glass counter, bench stock and repeated pickup", folder, flush=True)


if __name__ == "__main__":
    run()
