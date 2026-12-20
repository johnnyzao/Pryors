"""Resolve referências locais sem copiar ou alterar os recursos."""
import argparse
from pathlib import Path


def project_root():
    for folder in (*Path(__file__).resolve().parents, Path.cwd()):
        if (folder / "Pryors.uproject").is_file():
            return folder
    raise SystemExit("Executa o script a partir da raiz do Pryors.")



root = project_root()
docs = root / "Docs/Identidade"
ui = root / "Source/Pryors/UI"
assets = root / "Assets/Interface"
scene = docs / "Bruma/EmJogo/cenas"
icons = assets / "HUD/BrumaIcons"
areas = {
    "base": [docs/"Tipografia.md", docs/"Paleta-Sal-Cobalto.md", ui/"PryorsFonts.h", ui/"PryorsBruma.h"],
    "entrada": [docs/"Entrada.md", docs/"Entrada/Tambor.jpg", ui/"PryorsIntro.cpp", ui/"PryorsMenu.h"],
    "definicoes": [ui/"PryorsSettingsPanel.cpp", ui/"PryorsMenu.h", docs/"Entrada/Tambor.jpg"],
    "hud": [docs/"HUD.md", docs/"HUD-Funcoes.md", scene/"baia/HUD.png", ui/"PryorsBrumaHUD.cpp"],
    "inventario": [scene/"inventario.png", assets/"Inventario", ui/"PryorsFieldInventoryUI.cpp", ui/"PryorsFieldInventoryInput.cpp"],
    "mapa": [ui/"PryorsWorldMap.cpp", ui/"PryorsChart.h", docs/"Icones.md", icons/"Cobalto/bussola.svg"],
    "icones": [docs/"Icones.md", icons/"Cobalto", icons/"Sal"],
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
            parser.error(f"{area} desconhecida. Escolhe entre {', '.join(areas)}")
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
