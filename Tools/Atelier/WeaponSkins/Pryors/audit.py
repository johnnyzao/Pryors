"""Audit package paths and relative import sources after the cold Unreal load."""
from pathlib import Path
import json
import re
import hashlib

here = Path(__file__).resolve().parent
delivery = here / "delivery"
family = "Pryors/Equipment/Weapons"
approved = json.loads((here / "approved.json").read_text())
verified = json.loads((here / "verified.json").read_text())
assert len(approved) == 13 and approved.keys() == verified.keys()
parent = f"/Game/{family}/M_PryorsFinish"
packages = {parent: {f"/Game/{family}/MK4A/T_MK4A_{k}" for k in ("BaseColor","Normal","RM")}}
for key, bindings in verified.items():
    folder = f"/Game/{family}/{key}/Skins/Pryors"
    maps = {f"{folder}/T_{key}_Pryors_{k}" for k in ("BaseColor","ORM")}
    expected = maps | {f"/Game/{family}/{key}/T_{key}_Normal"}
    assert {v.split(".")[0] for v in bindings.values()} == expected
    packages[f"{folder}/MI_{key}_Pryors"] = expected | {parent}
    packages.update({s:set() for s in maps})
assert len(packages) == len(list(delivery.rglob("*.uasset"))) == 40
assert len(list(delivery.rglob("*.png"))) == 26
for package, deps in packages.items():
    file = delivery / "Content" / (package.removeprefix("/Game/") + ".uasset")
    data = file.read_bytes()
    paths = {v.decode() for v in re.findall(rb"/Game/[A-Za-z0-9_/]+",data)}
    if file.name.startswith("T_"):
        paths.discard(package.rsplit("/", 1)[0])  # Interchange contentImportPath
    assert paths == deps | {package}, (package,paths,deps)
    if file.name.startswith("T_"):
        source, = set(re.findall(rb'"RelativeFilename"\s*:\s*"([^"]+)"',data))
        path = (file.parent / source.decode()).resolve()
        key = path.parents[2].name
        assert path.is_relative_to(delivery / "Assets")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == approved[key][path.name]
print("PASS 40 package paths, 13 material bindings, 26 relative source paths and PNG hashes")
