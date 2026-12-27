"""Market asset/field catalogue consistency. Use --content after importing the hall and icons."""
import argparse
import json
import re
import struct
from market_hall_layout import ROOT, PLAN, ASSETS, manifest, displays


def check(content):
    source = ROOT / "Source/Pryors"
    v3 = ROOT / "Assets/Interface/Inventory/V3"
    content_root = ROOT / "Content/Pryors"
    destination = content_root / "Environments/Interiors/CornerMarket"
    products = manifest("Displays")["pieces"]
    runtime = PLAN.with_name("PryorsMarket.cpp").read_text(encoding="utf-8-sig")
    grid = (source / "Gameplay/PryorsFieldGrid.cpp").read_text(encoding="utf-8-sig")
    field = (source / "Gameplay/PryorsFieldGrid.h").read_text(encoding="utf-8-sig")
    portuguese = (source / "Core/PryorsPortuguese.inl").read_text(encoding="utf-8-sig")
    translations = dict(re.findall(r'\{TEXT\("([^"]+)"\),TEXT\("([^"]+)"\)\}', portuguese))
    assert "Groceries" in translations
    assert "GroceryFirst=154, GroceryLast=168" in field
    assert "if (IsGrocery(Kind)) return 12;" in grid
    shapes = re.findall(r'\{TEXT\("(\w+)"\),FVector\(([\d.,]+)\)\}', runtime)
    defs = {154+int(i): (name, int(price)) for i, name, price in
            re.findall(r'case GroceryFirst\+(\d+): Name=TEXT\("([^"]+)"\); Value=(\d+);', grid)}
    artwork = {int(i): title for i, title in re.findall(r"^(\d+) (.+)$", (v3/"heists.txt").read_text().strip(), re.M)}
    textures = json.loads((v3/"textures.json").read_text(encoding="utf-8"))
    by_target = {entry["target"]: entry for entry in textures}
    assert len(by_target) == len(textures)
    assert len(defs) == len(shapes) == 15
    for i, (mesh, size) in enumerate(shapes, 154):
        description = products["SM_MarketGoods_"+mesh]
        assert list(map(float, size.split(","))) == description["size_cm"], (mesh, size, description)
        name, price = defs[i]
        assert price > 0 and name in translations and artwork[i] == name, (i, name)
        target = f"Art/Clay/HUD/Inventory/T_Field_{i}"
        icon = by_target[target]
        assert icon["item"] == name and (v3/"Originals"/(name+".png")).is_file()
        data = (v3/icon["file"]).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">IIBB", data[16:26]) == (256, 256, 8, 6), name
        if content:
            assert (content_root/(target+".uasset")).is_file(), target
    for name in products:
        for lod in ("", "_LOD1", "_LOD2"):
            assert (ASSETS/"Displays"/(name+lod+".fbx")).stat().st_size > 1000, name
        if content:
            assert (destination/(name+".uasset")).is_file(), name
    if content:
        assert (destination/"SM_MarketHall.uasset").is_file()
    assert len(list(displays(PLAN.read_text()))) == 90
    print(f"PASS Market Hall catalogue. {len(shapes)} products, 15 prices, 15 PT-PT names, 15 V3 cutouts, "
          f"{len(products)*3} FBX sources" + (", 35 Unreal packages." if content else "."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--content", action="store_true")
    check(parser.parse_args().content)
