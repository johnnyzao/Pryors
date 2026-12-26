"""Resolves local references without copying or altering the resources."""
import argparse
from pathlib import Path


def project_root():
    for folder in (*Path(__file__).resolve().parents, Path.cwd()):
        if (folder / "Pryors.uproject").is_file():
            return folder
    raise SystemExit("Executa o script a partir da raiz do Pryors.")



root = project_root()
docs = root / "Docs/Identity"
ui = root / "Source/Pryors/UI"
assets = root / "Assets/Interface"
reference = docs / "Reference"
icons = assets / "HUD/HazeIcons"
areas = {
    "base": [docs/"README.md", docs/"Typography.md", ui/"PryorsFonts.h", ui/"PryorsInk.h", ui/"PryorsKeyArt.h", ui/"PryorsNotice.h"],
    "entrada": [docs/"Entry.md", reference/"menu.jpg", ui/"PryorsIntro.cpp", ui/"PryorsMenu.h"],
    "definicoes": [ui/"PryorsSettingsPanel.cpp", ui/"PryorsSettingsBoard.cpp", reference/"paper.jpg"],
    "hud": [docs/"HUD.md", docs/"HUD-Functions.md", reference/"keys.jpg", ui/"PryorsHazeHUD.cpp"],
    "inventario": [reference/"item.jpg", assets/"Inventory/V3", ui/"PryorsFieldInventoryUI.cpp", ui/"PryorsFieldInventoryInput.cpp"],
    "mapa": [ui/"PryorsWorldMap.cpp", ui/"PryorsChart.h", docs/"Icons.md", icons/"Cobalt/compass.svg"],
    "icones": [assets/"Inventory/V3/README.md", reference/"item.jpg", docs/"Icons.md", icons/"Cobalt"],
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("areas", nargs="*", help=", ".join(areas))
    selection = parser.parse_args().areas
    if not selection:
        print(", ".join(areas))
        raise SystemExit
    missing = False
    for area in dict.fromkeys(["base", *selection]):
        if area not in areas:
            parser.error(f"Unknown {area}. Choose one of {', '.join(areas)}")
        print(f"[{area}]")
        for path in areas[area]:
            if not path.exists():
                missing = True
                print("EM FALTA", path)
            else:
                print(path)
                if path.parent == icons:
                    print("  ", ", ".join(p.name for p in sorted(path.glob("*.svg"))))
    raise SystemExit(int(missing))
