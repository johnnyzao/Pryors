"""Search motion candidates offline, grouped by source."""
import argparse
import os
from pathlib import Path
import re
import unicodedata

from refresh_catalog import refs, ual

ALIASES = {
    "salto saltar saltos": "jump", "correr corrida": "run jog sprint",
    "andar caminhar": "walk", "deslizar deslize": "slide",
    "recarregar recarga": "reload", "disparar disparo": "fire shoot",
    "pistola": "pistol", "espingarda": "rifle shotgun", "agachar agachado": "crouch",
    "nadar natacao": "swim", "subir escalar": "climb mantle",
    "abrir": "open", "caixa bau": "chest", "transportar carregar": "carry",
    "comer beber consumir": "consume", "lancar atirar": "throw",
    "aterrar aterragem": "land", "queda cair": "fall", "telemovel": "phone",
    "colher colheita": "harvest", "plantar": "plant", "levantar": "laytoidle",
    "parado repouso": "idle", "soco": "hook punch", "frente": "fwd forward",
    "esquerda": "left", "direita": "right", "impacto": "hit knockback",
}


def terms(query):
    plain = unicodedata.normalize("NFKD", query.lower()).encode("ascii", "ignore").decode()
    for word in re.findall("[a-z0-9]+", plain):
        if word in ("de", "a", "o", "uma", "um", "se", "em"):
            continue
        yield next((values.split() for keys, values in ALIASES.items()
                    if word in keys.split()), [word])


def candidates(source, root):
    if source == "Quaternius":
        for row in (refs / "quaternius.txt").read_text().splitlines():
            model, name = row.split()
            yield name, root / model
        return
    paths = {}
    if source == "Lyra":
        for row in (refs / "lyra.txt").read_text().splitlines():
            paths[row] = root / row
    if root.is_dir():
        prefixes = ("M_", "AM_") if source == "GASP" else ("MM_", "MF_", "AM_")
        for folder in (root / "Content", root / "Plugins"):
            for path in folder.rglob("*.uasset"):
                if "Animations" in path.parts and path.name.startswith(prefixes):
                    paths[path.relative_to(root).as_posix()] = path
    for key in sorted(paths):
        yield paths[key].stem, paths[key]


def main():
    samples = Path("E:/EpicGames/Samples")
    roots = {
        "GASP": Path(os.getenv("GASP_ROOT", samples / "GameAnimationSample")),
        "Lyra": Path(os.getenv("LYRA_ROOT", samples / "LyraStarterGame")),
        "Quaternius": Path.home() / ".cache/pryors/quaternius" / ual,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="*")
    parser.add_argument("--source", choices=roots)
    parser.add_argument("--limit", type=int, default=5, help="Rows per source, zero for all")
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    groups = list(terms(" ".join(args.query)))
    for source, root in roots.items():
        if args.source and args.source != source:
            continue
        hits = []
        for name, path in candidates(source, root):
            if not all(any(term in name.lower() for term in group) for group in groups):
                continue
            local = path.is_file() and path.stat().st_size > 256
            if local or not args.local:
                hits.append((not local, name, path))
        print(f"{source}: {len(hits)} matches ({sum(not h[0] for h in hits)} local)")
        for remote, name, path in sorted(hits)[:args.limit or None]:
            location = path.relative_to(root) if remote else path
            print(f"  [{'reference' if remote else 'local'}] {name} | {location}")


if __name__ == "__main__":
    main()
