"""Offline test for coplanar faces on occupied plots, including raid rebuilds.

The fixed groups are compared in plot space. Moving pieces and loose props
are checked individually, not against other objects at arbitrary play times.
"""
from pathlib import Path
import re
import numpy as np
from home_surface_overlap import triangles, ROOT

VISUALS = ROOT.parents[2] / "Source/Pryors/Visuals"
FILES = {p.stem[3:]: p for p in ROOT.rglob("SM_*_LOD*.fbx")}

# Last visible replacement after FitBay and ClearPlotPart.
FITTED = {
    "FirstRooms_Room_Worn": "FirstBay",
    "SecondInterior_SecondProps": "ClearSecondBay",
    "SecondInterior_OldLitter": "ClearPassage",
    "SecondJoinery_RanchParts": "SecondTrim",
    "SecondJoinery_SecondGlass": "SecondPane",
    "SecondJoinery_SecondProps": "SecondShutters",
    "SecondHouse_RanchWall": "SecondInside",
    "SecondHouse_SecondSiding": "SecondOutside",
    "SecondInterior_SteelProps": "SecondFridge",
    "SecondFurnish_OldRoom": "ClearSecondFurnish_OldRoom",
    "ThirdAccess_BanditParts": "ThirdBay",
    "Third_SteelProps": "ThirdFridge",
    "ThirdWear_OldMarks": "ThirdPatina",
    "ThirdDetail_OldLitter": "ThirdNote",
    "FourthHouse_FourthParts": "FourthBay",
    "Brick_Props": "ClearBrickSplit",
}
HIDDEN = {"ThirdWear_HouseFurniture", "SecondInterior_HouseFurniture", "FourthHouse_HomeBedroom"}


def placed(home, level):
    file = "Homes.h" if home == "Ranch" else home + ".inl"
    source = (VISUALS / ("PryorsNeighbourhood" + file)).read_text(encoding="utf-8")
    rows = source.split(home + "Meshes[]")[1].split("};")[0]
    if home == "Ranch":
        shift = re.search(r"RanchShift=([\d.]+)", source)[1]
        rows = rows.replace("RanchShift", shift)
    for key, x, y, z, yaw in re.findall(r'\{"([^"]+)",([^,]+),([^,]+),([^,]+),([^,]+),', rows):
        if key.startswith("/") or home + key in HIDDEN:
            continue
        name = FITTED.get(home + key, (home + key).removesuffix("_Worn"))
        lod = level
        while lod and f"{name}_LOD{lod}" not in FILES:
            lod -= 1
        path = FILES[f"{name}_LOD{lod}"]
        # The FBX coordinates retain Blender's Y axis.
        angle = -np.radians(float(yaw))
        c, s = np.cos(angle), np.sin(angle)
        rotation = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        yield name, triangles(path) @ rotation + [float(x), -float(y), float(z)]


def conflicts(parts):
    labels, arrays = zip(*parts)
    faces = np.concatenate(arrays)
    ends = np.cumsum([len(a) for a in arrays])
    low, high = faces.min(1), faces.max(1)
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    sizes = np.linalg.norm(normals, axis=1)
    normals /= np.maximum(sizes[:, None], 1e-12)

    # Bucket by facing and plane. Ignore degenerate triangles and opposite faces.
    planes = {}
    for i in np.flatnonzero(sizes > 1e-6):
        key = (*normals[i].round(4), round(float(faces[i, 0] @ normals[i]), 4))
        planes.setdefault(key, []).append(i)
    pairs = []
    for group in planes.values():
        if len(group) < 2:
            continue
        k = np.argmax(abs(normals[group[0]]))
        u, v = [axis for axis in range(3) if axis != k]
        order = np.array(group)
        order = order[low[order, u].argsort()]
        stops = low[order, u].searchsorted(high[order, u] - .0001)
        for h, i in enumerate(order):
            if stops[h] <= h + 1:
                continue
            j = order[h + 1:stops[h]]
            j = j[(low[j, v] < high[i, v] - .0001) & (high[j, v] > low[i, v] + .0001)]
            pairs.extend((i, other) for other in j)
    if not pairs:
        return []
    i, j = np.array(pairs).T
    # Positive penetration on every edge excludes normal shared seams.
    keep = np.ones(len(i), bool)
    for p, q in ((i, j), (j, i)):
        for k in range(3):
            edge = faces[p, (k + 1) % 3] - faces[p, k]
            axis = np.cross(normals[p], edge)
            axis /= np.maximum(np.linalg.norm(axis, axis=1)[:, None], 1e-12)
            distance = np.einsum("ijk,ik->ij", faces[q] - faces[p, k, None, :], axis)
            keep &= distance.max(1) > .00005
    return [(labels[ends.searchsorted(a, side="right")], labels[ends.searchsorted(b, side="right")],
             tuple(low[a].round(4))) for a, b in zip(i[keep], j[keep])]


if __name__ == "__main__":
    errors = []
    for home in ("First", "Second", "Third", "Ranch", "Fourth", "Brick"):
        for level in range(3):
            hits = conflicts(placed(home, level))
            print(home, level, len(hits), "overlaps")
            errors.extend(hits)
    count = 0
    for path in ROOT.rglob("*.fbx"):
        folder = path.relative_to(ROOT).parts[0]
        if folder not in {"pieces", "Kitchen", "Dressing", "Yard", "Secrets", "Exterior"} and not re.search("Door|Garage|Gate", path.name):
            continue
        # BrickBay is an intermediate source used to generate BrickSplit.
        if path.stem.startswith("SM_BrickBay_") or path.stem.split("_LOD")[0][3:] in FITTED.values():
            continue
        count += 1
        errors.extend(conflicts([(path.stem, triangles(path))]))
    print(count, "individual mesh files checked")
    assert not errors, (len(errors), errors[:10])
