"""Generate the BrickHome FHome/FHouseData initializer from the checked house plan."""
import json
import math
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "Pryors.uproject").is_file())
HOUSE = Path(__file__).resolve().parent / "plan"
OUT = ROOT / "output/house-rescue-brick/BrickHome.inc"
SHIFT = 4.91
# Plants of the approved yard, already in the axes of the game.
TREES = [(-25.3, -17.21), (-24.1, 0.79), (-16.5, 18.29), (-21.3, 20.29), (12.9, 11.39), (29.2, -3.21), (13.7, 6.79), (21.5, -6.21), (-8.3, -22.21), (7.7, -22.21)]
HEDGES = [(-28.8, 9.09, -27.8, 13.09), (-24, 8.09, -23, 12.09), (6.6, 22.84, 12.4, 23.64), (9.9, 14.09, 16.9, 15.19), (25, -22.51, 30, -21.51), (-26, -23.11, -22, -22.11), (9, 9.49, 9.8, 13.49), (-16.4, 13.89, -11.6, 14.69)]


def compact_solids(lines):
    # Compare the exact decimal coordinates emitted to C++, including base plus height.
    from decimal import Decimal
    boxes = {}
    for line in lines:
        x0, y0, x1, y1, z, height = map(Decimal, line.strip().translate(str.maketrans('', '', '{}')).rstrip(',').split(','))
        boxes.setdefault((x0, y0, z, x1, y1, z + height), line)

    def covers(outer, inner):
        return all(outer[i] <= inner[i] and outer[i+3] >= inner[i+3]
                   and outer[i] < outer[i+3] for i in range(3))

    # All Brick solids are invisible BlockAll boxes. Keep first occurrence and source order.
    return [line for box, line in boxes.items()
            if not any(other != box and covers(other, box) for other in boxes)]


def number(value):
    value = round(float(value), 4)
    if value == int(value):
        return str(int(value))
    return f"{value:.4f}".rstrip("0").rstrip(".")


def xy(x, y):
    return number(x), number(y - SHIFT)


def area(values):
    x0, y0, x1, y1 = values
    return "{" + ",".join((number(x0), number(y0-SHIFT), number(x1), number(y1-SHIFT))) + "}"


def sign_for(wall):
    x0, y0, x1, y1 = wall["box"]
    along_x = x1-x0 > y1-y0
    boundaries = (
        ("y", -14, -20, 11, -1), ("x", 11, -14, 0, 1),
        ("y", 0, -10, 11, 1), ("x", -10, 0, 17.4, 1),
        ("y", 17.4, -20, -10, 1), ("x", -20, -14, 17.4, -1),
        ("y", 21, -13, -8, -1), ("x", -13, 21, 25, -1),
        ("y", 25, -13, -8, 1), ("x", -8, 21, 25, 1),
    )
    for axis, line, lo, hi, sign in boundaries:
        if along_x != (axis == "y"):
            continue
        edge = y0 if axis == "y" else x0
        edge2 = y1 if axis == "y" else x1
        wall_lo, wall_hi = (x0, x1) if axis == "y" else (y0, y1)
        if (abs(edge-line) < 0.011 or abs(edge2-line) < 0.011) and min(wall_hi, hi)-max(wall_lo, lo) > 0.02:
            return sign
    return 0


def split_wall(wall):
    openings = sorted(wall["op"], key=lambda item: item["at"])
    x0, y0, x1, y1 = wall["box"]
    along_x = x1-x0 > y1-y0
    wall_edges = (y0, y1) if along_x else (x0, x1)
    lo, hi = (x0, x1) if along_x else (y0, y1)
    cuts = set()
    for axis, line, bound_lo, bound_hi, _ in (
        ("y", -14, -20, 11, -1), ("x", 11, -14, 0, 1),
        ("y", 0, -10, 11, 1), ("x", -10, 0, 17.4, 1),
        ("y", 17.4, -20, -10, 1), ("x", -20, -14, 17.4, -1),
        ("y", 21, -13, -8, -1), ("x", -13, 21, 25, -1),
        ("y", 25, -13, -8, 1), ("x", -8, 21, 25, 1),
    ):
        if along_x != (axis == "y") or not any(abs(edge-line) < 0.011 for edge in wall_edges):
            continue
        cuts.update(v for v in (bound_lo, bound_hi) if lo+0.01 < v < hi-0.01)
    limits = [lo, *sorted(cuts), hi]
    pieces = []
    for start, end in zip(limits, limits[1:]):
        assigned = [item for item in openings if start-0.01 <= item["at"] and
                    (item["at"] < end-0.01 or (end == hi and item["at"] <= end+0.01))]
        box = [start, y0, end, y1] if along_x else [x0, start, x1, end]
        pieces.append((box, assigned))
    assert sum(len(items) for _, items in pieces) == len(openings), wall
    while any(len(items) > 5 for _, items in pieces):
        index = next(i for i, (_, items) in enumerate(pieces) if len(items) > 5)
        box, items = pieces.pop(index)
        x0, y0, x1, y1 = box
        along_x = x1-x0 > y1-y0
        candidates = []
        for i in range(1, len(items)):
            gap = items[i]["at"]-items[i]["w"]/2-(items[i-1]["at"]+items[i-1]["w"]/2)
            if gap > 0 and i <= 5 and len(items)-i <= 5:
                candidates.append((gap, i))
        assert candidates, (wall, len(items))
        _, cut_at = max(candidates)
        cut = (items[cut_at-1]["at"]+items[cut_at-1]["w"]/2 +
               items[cut_at]["at"]-items[cut_at]["w"]/2)/2
        if along_x:
            left, right = [x0, y0, cut, y1], [cut, y0, x1, y1]
        else:
            left, right = [x0, y0, x1, cut], [x0, cut, x1, y1]
        pieces.extend(((left, items[:cut_at]), (right, items[cut_at:])))
    return pieces


def door_mark(plan, door_id, fallback_way=1):
    for wall in plan["walls"]:
        x0, y0, x1, y1 = wall["box"]
        along_x = x1-x0 > y1-y0
        for opening in wall["op"]:
            if opening.get("id") != door_id:
                continue
            x, y = ((opening["at"], (y0+y1)/2) if along_x else ((x0+x1)/2, opening["at"]))
            return x, y-SHIFT, 0, sign_for(wall) or fallback_way, along_x
    raise ValueError(f"Missing wall opening {door_id}")


def direction(value):
    value = str(value).strip().lower()
    return (value.endswith("x"), -1 if value.startswith("-") else 1)


def mark(x, y, z=0, way=1, along_x=False):
    return "{" + ",".join((number(x), number(y), number(z), number(way), "true" if along_x else "false")) + "}"


def solid(area_value, z, high):
    return "{" + area(area_value) + "," + number(z) + "," + number(high) + "}"


def main():
    plan = json.loads((HOUSE / "plan.json").read_text(encoding="utf-8"))
    places = json.loads((HOUSE / "place.json").read_text(encoding="utf-8"))
    collision = json.loads((HOUSE / "collision.json").read_text(encoding="utf-8"))
    build = json.loads((ROOT / "Assets/Environments/Homes/Brick/plan/build.json").read_text(encoding="utf-8"))
    lines = [
        "// Generated by Assets/Environments/Homes/Brick/generate_fhome.py. Coordinates are recentered by 4.91 m on Y.",
        "// Add inside PryorsNeighbourhoodPlan after the shared FHome/FHouseData declarations.",
        "inline constexpr FWall BrickWalls[]={",
    ]
    wall_count = 0
    for wall in plan["walls"]:
        for box, openings in split_wall(wall):
            x0, y0, x1, y1 = box
            vertical = x1-x0 <= y1-y0
            holes = []
            for opening in openings:
                at = opening["at"]-SHIFT if vertical else opening["at"]
                holes.append("{" + ",".join((number(at), number(opening["w"]),
                    number(opening["z0"]), number(opening["z1"]),
                    "true" if opening["kind"] == "window" else "false",
                    "true" if opening["kind"] == "garage" else "false")) + "}")
            hole_text = "{" + ",".join(holes) + "}" if holes else "{}"
            lines.append("    {" + ",".join((number(x0), number(y0-SHIFT), number(x1), number(y1-SHIFT),
                hole_text, str(len(holes)), str(sign_for({"box": box})))) + "},")
            wall_count += 1
    lines.append("};\ninline constexpr FRoom BrickRooms[]={")
    floors = {
        "Garagem": "Concrete", "Armazém": "Concrete", "Sala dos guardas": "Concrete",
        "Entrada": "Concrete", "Corredor": "Concrete", "Sala": "Concrete",
        "Cozinha": "Tiles", "Escritório do chefe": "Boards", "Segundo quarto": "Concrete",
        "Casa de banho": "Tiles", "Quarto do chefe": "Boards", "Guarita": "Concrete",
    }
    for room in plan["rooms"]:
        x0, y0, x1, y1 = room["box"]
        lines.append(f"    {{{number(x0)},{number(y0-SHIFT)},{number(x1)},{number(y1-SHIFT)},EFloor::{floors[room['name']]}}},")
    lines.append("};\ninline constexpr FRoof BrickRoofs[]={")
    for roof in plan["roofs"]:
        x0, y0, x1, y1 = roof
        lines.append(f"    {{{number(x0)},{number(y0-SHIFT)},{number(x1)},{number(y1-SHIFT)},0,false,0}},")
    lines.append("};\ninline constexpr FPath BrickPaths[]={")
    paths = [plan["pad"], *plan["lane"], *plan["slab"], plan["shop"]["floor"]]
    # Setts everywhere except under the container and the workshop.
    for i, p in enumerate(paths):
        kind = "Concrete" if i in (0, len(paths)-1) else "Paving"
        lines.append(f"    {{{number(p[0])},{number(p[1]-SHIFT)},{number(p[2])},{number(p[3]-SHIFT)},EPath::{kind}}},")
    lines.append("};\ninline constexpr FThing BrickYard[]={")
    for x, y in TREES:
        lines.append(f"    {{{number(x)},{number(y)},{number(x+.6)},{number(y+.6)},2.8,EThing::Tree}},")
    for box in HEDGES:
        lines.append("    {" + ",".join(number(v) for v in box) + ",1.9,EThing::Hedge},")
    lines.append("};\ninline constexpr FArea BrickPosts[]={")
    post_boxes = [*plan["piers"]]
    for piece in plan["shop"]["solids"]:
        if piece.get("name") == "Tarp" and piece.get("h", 0) > 2:
            post_boxes.append(piece["box"])
    for p in post_boxes:
        lines.append(f"    {area(p)},")
    lines.append("};\ninline constexpr FSpot BrickCars[]={")
    for y in plan["DOORS"]:
        lines.append(f"    {{{number(plan['PARK'])},{number(y-SHIFT)},0}},")
    lines.append("};\ninline constexpr FMark BrickLamps[]={")
    for x, y in plan["lights"]:
        lines.append(f"    {mark(x,y-SHIFT,2.7)},")
    lines.append("};\ninline constexpr FSolid BrickSolids[]={")
    start = len(lines)
    for row in collision["structure"]:
        if row.get("type") == "floor":  # The street supplies a pierced floor at the actual plot bounds.
            continue
        lines.append("    " + solid(row["b"], row["z0"], row["z1"]-row["z0"]) + ",")
    if collision["units"] != "metres" or collision["frame"] != "plan":
        raise ValueError("Brick collisions require plan coordinates in metres")
    for row in collision["props"]:
        # Wall openings already have jambs, lintels and glazing. The bounding
        # box of the entire frame would seal the doorway or garage.
        piece = row["piece"]
        if piece.startswith(("BrickDoorFrame", "BrickGarageFrame", "BrickWindow")):
            continue
        if piece in {"BrickLowWall", "SmallSafe"}:  # Removed wall and independently drawn safe.
            continue
        cx, cy, cz = row["centre"]
        width, depth, height = row["size"]
        angle = math.radians(row["yaw"])
        w = abs(math.cos(angle))*width + abs(math.sin(angle))*depth
        d = abs(math.sin(angle))*width + abs(math.cos(angle))*depth
        if piece == "OldKitchen":
            # The fitted BrickSplit counter starts past the oven and ends below the microwave.
            lines.append("    " + solid([5.025, -13.8, 7.25, -13.16], 0, .90) + ",")
            continue
        if piece == "BrickPlanks" and row["index"] == 158:
            # Leave 2 cm at the loose ends beside the warehouse door.
            w -= .04
        area_value = [cx-w/2, cy-d/2, cx+w/2, cy+d/2]
        lines.append("    " + solid(area_value, cz-height/2, height) + ",")
    for row in plan["shop"]["solids"]:
        box = row.get("b", row.get("box"))
        z0 = row.get("z0", 0)
        z1 = row.get("z1", row.get("h", 0))
        lines.append("    " + solid(box, z0, z1-z0) + ",")
    # Fixed open panels, in game metres. Leave the handles and the full doorway clear.
    lines.extend(["    {{-17.79,-10.51,-17.71,-8.92},0.01,2.38},",
                  "    {{-16.19,-12.61,-14.6,-12.53},0.01,2.38},"])
    lines[start:] = compact_solids(lines[start:])
    count = len(lines) - start
    lines.append("};")
    lines.append("inline constexpr FFixed BrickMeshes[]={")
    for suffix in sorted(build["buckets"]):
        shade = "false" if suffix == "_Glass" else "true"
        lines.append(f"    {{\"{suffix}\",0,0,0,0,0,{shade},false}},")
    for item in places:
        if "bairro/garagem/" not in item["path"]:
            continue
        name = item["piece"]
        x, y = xy(item["x"], item["y"])
        lines.append(f"    {{\"/Game/Pryors/Environments/Neighbourhood/SM_{name}\",{x},{y},{number(item['z'])},{number(90-item['face'])},80,true,false}},")
    # Plants in the three brick planters: long side, soil height and how many.
    PLANTERS = {"BrickPlanterLong": (5.2, .55, 9), "BrickPlanterDoor": (2.1, .45, 4), "BrickPlanterWindow": (2.6, .45, 5)}
    for item in places:
        if item["piece"] not in PLANTERS:
            continue
        long, soil, many = PLANTERS[item["piece"]]
        x, y = item["x"], item["y"]-SHIFT
        for i in range(many):
            off = long*((i+.5)/many-.5)
            at = (x, y+off) if item["face"] % 180 else (x+off, y)
            name = "TuftFlowers" if i % 3 != 1 else "TuftGreen"
            lines.append(f"    {{\"/Game/Pryors/Environments/Plants/SM_{name}\",{number(at[0])},{number(at[1])},{number(soil)},{(i*137)%360},60,false,false}},")
    for item in plan["shop"]["pieces"]:
        name = item["id"]
        x, y = xy(*item["at"])
        lines.append(f"    {{\"/Game/Pryors/Environments/Neighbourhood/SM_{name}\",{x},{y},0,{number(item['turn'])},80,true,false}},")
    lines.append("};")
    model_names = {"Bed": "Bed", "SmallSafe": "SmallSafe", "Locker": "Locker", "BrickBossDesk": "Desk"}
    lines.append("inline constexpr FPlaced BrickSet[]={")
    for item in places:
        if item["piece"] not in model_names:
            continue
        turn = int(round((90-item["face"])/90)) % 4
        lines.append(f"    {{EModel::{model_names[item['piece']]},{number(item['x'])},{number(item['y']-SHIFT)},{turn},{number(item['z'])},1,1}},")
    lines.append("};")

    front = door_mark(plan, "Porta da entrada")
    back = door_mark(plan, "Cozinha para o quintal")
    camera = plan["cameras"][-1]
    axis, way = direction(camera[2])
    key = plan["keys"]
    key_axis, key_way = direction(key[2])
    siren = plan["siren"]
    lines.append("inline constexpr FHouseData BrickData{\"Brick\",4.91,3,")
    lines.append("    " + mark(*front) + ",")
    lines.append("    " + mark(*back) + ",")
    lines.append("    " + mark(camera[0], camera[1]-SHIFT, 2.6, way, axis) + ",")
    lines.append("    " + mark(siren[0], siren[1]-SHIFT, 3.6) + ",")
    lines.append("    " + mark(key[0], key[1]-SHIFT, 1.45, key_way, key_axis) + ",")
    lines.append("    {0,0,0,0,false},")
    lines.append("    {")
    for x, y, _ in plan["units"]:
        lines.append("        " + mark(x,y-SHIFT,0) + ",")
    lines.append("    },\n    {")
    for x, y, direction_value, _ in plan["terminals"]:
        axis, way = direction(direction_value)
        lines.append("        " + mark(x,y-SHIFT,1.1,way,axis) + ",")
    lines.append("    },\n    {")
    for route in plan["rounds"]:
        lines.append("        {")
        for x, y in route:
            lines.append("            " + mark(x,y-SHIFT) + ",")
        lines.append("        },")
    stops = plan["guards"][1:3]
    lines.append("    },\n    {")
    for x, y, _ in stops:
        lines.append("        " + mark(x,y-SHIFT) + ",")
    lines.append("    },")
    lines.append(f"    1.645,0,0,{len(paths)-1},BrickMeshes,BrickSolids,BrickLamps,BrickPosts,BrickCars}};")
    container = plan["container"]
    # Stand inside the cabin, 1.75 m behind the sill, as in the other owner home.
    hatch = ((container[0]+container[2])/2, (container[1]+container[3])/2-2.65-1.75)
    vent = plan["vent"]
    power = (-6, -14.1)  # Keep the service box beside the wall, clear of the street entrance.
    lines.append("inline constexpr FHome BrickHome{")
    lines.append(f"    {number(plan['lot'][0])},{number(plan['lot'][2])},{number(plan['lot'][3]-plan['lot'][1])},0,")
    lines.append(f"    {area([container[0],container[1],container[2],container[3]])},")
    lines.append(f"    {area(plan['shop']['floor'])},")
    lines.append(f"    {{{number(hatch[0])},{number(hatch[1]-SHIFT)},0}},{{{number(vent[0])},{number(vent[1]-SHIFT)},0}},")
    gate = (plan["lot"][3]-plan["lot"][1])/2+10
    lines.append(f"    {{{number(power[0])},{number(power[1]-SHIFT)},0}},{{0,{number(gate)},-Pi/2}},")
    lines.append("    BrickWalls,{BrickYard,std::span<const FThing>{}},")
    lines.append("    {std::span<const FThing>{},std::span<const FThing>{},std::span<const FThing>{}},")
    lines.append("    {BrickSet,std::span<const FPlaced>{},std::span<const FPlaced>{}},")
    lines.append(f"    BrickRooms,BrickRoofs,BrickPaths,180,&BrickData}};")
    lines.append(f"// Collision boxes: {count} static boxes. Dynamic garage and person doors stay with the runtime door system.")
    lines.append("// Plan: six guards, seven devices, five camera positions and three four-point patrol routes are included in BrickData.")
    lines.append("// Set includes the desk, ten lockers, bed and small safe. Gate start is Deep/2+10 m.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} with {len(plan['walls'])} walls, {len(plan['rooms'])} rooms, {len(build['buckets'])} aggregate meshes and {count} solids")


if __name__ == "__main__":
    main()
