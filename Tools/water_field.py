"""Bake linear shoreline proximity from the two production maps, in metres."""
import json
from pathlib import Path

import cv2
import numpy as np
from porto_bridge import pieces

ROOT = Path(__file__).resolve().parents[1]
SIZE = 4096
SCALE = 2
RIVER = ROOT / "Assets/Maps/PortoGaia/River"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def pixels(points):
    return np.rint(np.asarray(points) * SCALE + SIZE/2 - .5).astype(np.int32)


def crossings(triangles, level):
    # Clip each triangle at the actual water surface. Omit coplanar faces.
    below = triangles[:, :, 2] < level
    mask = below.any(axis=1) & ~below.all(axis=1)
    a = triangles[mask]
    b = np.roll(a, -1, axis=1)
    cut = (a[:, :, 2] < level) != (b[:, :, 2] < level)
    a, b = a[cut], b[cut]
    t = (level - a[:, 2]) / (b[:, 2] - a[:, 2])
    return (a[:, :2] + t[:, None]*(b[:, :2]-a[:, :2])).reshape(-1, 2, 2)


def piers(plan):
    for finish, x, y, z, length, width, height, yaw, pitch, solid in pieces(plan):
        if finish == "Granite" and solid and pitch == 90 and z-length/2 < -.05 < z+length/2:
            yield cv2.boxPoints(((x, y), (height, width), yaw))
    for road in plan["access"]:
        if road["kind"] != "access":
            continue
        start, end = np.array(road["p"])[[0,-1]]
        length = np.linalg.norm(end-start)
        axis = (end-start)/length
        yaw = np.degrees(np.arctan2(axis[1],axis[0]))
        for offset in range(20, int(length), 35):
            yield cv2.boxPoints((tuple(start + offset*axis), (3,14), float(yaw)))




def rim_field(survey, additions):
    """Previous foreshore is unchanged. Add only the intersections of new shelves."""
    lines=crossings(additions,-.05)
    mask=np.ones(survey.shape[:2],np.uint8)
    cv2.polylines(mask,list(pixels(lines)),False,0)
    result=survey.copy()
    result[:,:,0]=np.maximum(survey[:,:,0],proximity(mask))
    return result

def has_beach():
    return (ROOT/"Tools/porto_coast.py").is_file() and (RIVER/"ledges.json").is_file()


def porto(beach=False):
    data = read(RIVER / "terrain.json")
    pos = data["positions"]
    vertices = list(zip(pos[::3], pos[2::3], pos[1::3]))
    layers = (RIVER / "surfaces.bin").read_bytes()
    indices = data["indices"]
    faces = np.array(indices).reshape(-1, 3)[np.frombuffer(layers, np.uint8) == 0]
    reef = np.empty((0,3,3))
    if beach:
        from porto_coast import shape, ledges
        _, rocks, _ = shape(vertices, indices, layers, (RIVER / "cover.bin").read_bytes(),
                            read(RIVER / "layout.json")["coast"][0])
        reef = np.array(list(ledges(rocks, read(RIVER / "ledges.json")))).reshape(-1, 3, 3)
    lines = crossings(np.concatenate((np.array(vertices)[faces], reef)), -.05)
    if not len(lines) or np.abs(lines).max() >= SIZE/(2*SCALE)-6:
        raise ValueError("Porto coast outside atlas")
    mask = np.ones((SIZE, SIZE), np.uint8)
    cv2.polylines(mask, list(pixels(lines)), False, 0)
    for outline in piers(read(RIVER/"layout.json")):
        cv2.polylines(mask, [pixels(outline)], True, 0)
    print("Porto shoreline segments", len(lines), lines.min((0,1)), lines.max((0,1)))
    return proximity(mask)


def marina():
    plan = read(ROOT / "Assets/Maps/Marina/plan.json")
    land = np.zeros((SIZE, SIZE), np.uint8)
    for part in plan["terra"]:
        cv2.fillPoly(land, [pixels(np.array(part["pontos"])-[-200, 1200])], 1)
    edge = cv2.morphologyEx(land, cv2.MORPH_GRADIENT, np.ones((3,3), np.uint8))
    return proximity(1-edge)


def proximity(mask):
    metres = cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / SCALE
    return np.rint(255*np.maximum(0, 1-metres/6)).astype(np.uint8)


if __name__ == "__main__":
    red, green = porto(), marina()
    for channel in (red, green):
        assert channel.max() == 255 and np.count_nonzero(channel) > 10000
    dest = RIVER / "T_Shore.png"
    # A checkout without the beach generator can still rebuild both standard
    # cities without erasing the approved optional coastline in the blue channel.
    blue = porto(True) if has_beach() else cv2.imread(str(dest))[:, :, 0] if dest.exists() else red
    image = cv2.merge((blue, green, red))
    if not cv2.imwrite(str(dest), image):
        raise IOError("Cannot write water field")
