"""Refresh source metadata from pinned revisions. No Epic binaries are copied."""
import hashlib
import sys
import json
import re
from pathlib import Path
from urllib.request import urlopen

refs = Path(__file__).resolve().parents[1] / "references"
lyra = "7e87d760560a05cd61069f725471d948f4ddb190"
ual = "c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24"


def read(url):
    with urlopen(url, timeout=45) as response:
        return response.read()


def tree(repo, revision):
    data = json.loads(read(f"https://api.github.com/repos/{repo}/git/trees/{revision}?recursive=1"))
    if data["truncated"]:
        raise ValueError("Incomplete tree")
    return data["tree"]


if __name__ == "__main__":
    paths = sorted(item["path"] for item in tree("johnlogostini/Lyra", lyra)
                   if re.search(r"/Animations/(?:.*/)?M[MF]_[^/]+\.uasset$", item["path"]))
    raw = f"https://raw.githubusercontent.com/IAFahim/humanoid-clips/{ual}"
    report = read(raw + "/docs/phase3-retarget-parity.md").decode()
    clips = re.findall(r"\|\s*\d+\s*\|\s*`(UAL[12]_Standard.fbx)`\s*\|\s*`([^`]+)`", report)
    models = {Path(i["path"]).name: i["sha"] for i in tree("IAFahim/humanoid-clips", ual)
              if i["path"].endswith("_Standard.fbx")}
    print(len(paths), len(clips), len(set(clips)), models)
    if len(paths) != 480 or len(set(clips)) != 86 or set(models) != {p for p, _ in clips}:
        raise ValueError("Review source coverage before updating")
    (refs / "lyra.txt").write_text("\n".join(paths) + "\n", encoding="utf8")
    (refs / "quaternius.txt").write_text("".join(f"{p} {name}\n" for p, name in clips), encoding="utf8")
    if "--fetch" in sys.argv:
        folder = Path.home() / ".cache/pryors/quaternius" / ual
        folder.mkdir(parents=True, exist_ok=True)
        for name, sha in models.items():
            data = read(f"{raw}/com.humanoid.clips/Models/{name}")
            if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != sha:
                raise ValueError(name)
            (folder / name).write_bytes(data)
            print(name, len(data))
