"""Assemble the brick owner's 341 layout placements into five FBX families.

Run with Blender 4.5.15 using -b --factory-startup --python-exit-code 1 -P build.py.
Movable doors and garage equipment stay as separate game components/assets.
"""
import bpy
import json
import math
import struct
from collections import defaultdict
from pathlib import Path
from mathutils import Matrix
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / "output/bairro/casa-dono-tijolo"
PLACES = SRC / "modelo/place.json"
Y_SHIFT = 4.91
BUCKETS = ("_Brick", "_Wall", "_Trim", "_Glass", "_Props")
GARAGE_NAMES = {"CarLift", "Workbench", "ToolChest", "PaintShelf", "TyreRack", "Drums",
                "Compressor", "Hoist", "Welder"}
SX, SY, SW, SH = json.loads((ROOT/'output/bairro/primeira-casa/modelo/folhas/room_regions.json').read_text())['screen']  # The screen of the laptop on the OldRoom sheet.
# The three painted rooms share one plaster sheet. Linear multipliers of its colour.
TINT = {"BrickHouseOffice": (.218, .081, .047), "BrickHouseKitchen": (.303, .389, .241),
        "BrickHouseBedroom": (.207, .303, .359)}
INTERACTIVE_MODELS = {"Bed", "SmallSafe", "Locker", "BrickBossDesk"}


def read_glb(path):
    with path.open("rb") as stream:
        magic, version, length, size, kind = struct.unpack("<4sIIII", stream.read(20))
        assert magic == b"glTF" and version == 2 and length == path.stat().st_size, path
        return json.loads(stream.read(size))


def bucket(item):
    name = item["piece"]
    if item.get("part") == "glass":
        return "_Glass"
    if name.startswith(("BrickHouse", "BrickHut")):
        return "_Brick" if any(tag in name for tag in ("Outside", "Gables", "Roof")) else "_Wall"
    if any(tag in name for tag in ("Frame", "Window", "Entrance", "Gutter", "Downpipe")):
        return "_Trim"
    return "_Props"


def canonicalize_materials(objects):
    for obj in objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            if not slot.material:
                continue
            material = slot.material
            base = material.name.split(".")[0]
            canonical = bpy.data.materials.get(base)
            if canonical is None:
                material.name = base
            elif canonical != material:
                slot.material = canonical


def imported_templates(source):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(source))
    added = [obj for obj in bpy.data.objects if obj not in before]
    meshes = [obj for obj in added if obj.type == "MESH"]
    canonicalize_materials(meshes)
    templates = [(obj.data.copy(), obj.matrix_world.copy()) for obj in meshes]
    for obj in added:
        bpy.data.objects.remove(obj, do_unlink=True)
    assert templates, source
    return templates


def colour_mesh(mesh, piece):
    """Vertex colour: paint of the walls. On the OldRoom sheet it is only the light of the laptop screen."""
    for old in list(mesh.color_attributes):
        if piece not in ("RanchBunkBed", "RanchScreensTable"):
            mesh.color_attributes.remove(old)
    if mesh.color_attributes:
        mesh.color_attributes[0].name = "Color"
        return
    layer = mesh.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    uv = mesh.uv_layers[0].data
    rgb = TINT.get(piece, (1, 1, 1))
    for poly in mesh.polygons:
        value = rgb
        if mesh.materials[poly.material_index].name.startswith("M_OldRoom"):
            points = [uv[i].uv for i in poly.loop_indices]
            u, v = (sum(p[i] for p in points)/len(points) for i in (0, 1))
            lit = float(SX/1024 < u < (SX+SW)/1024 and 1-(SY+SH)/2048 < v < 1-SY/2048)
            value = (lit, lit, lit)
        for i in poly.loop_indices:
            layer.data[i].color = (*value, 1)


def repair_fixture(piece, lod):
    """Reuse the corrected basin and folded cardboard without touching First's packages."""
    original = ROOT / "output/bairro/primeira-casa/modelo"
    sys.path[:0] = [str(original), str(HERE.parent / "First")]
    from fixtures import rebuild
    mesh = rebuild(piece, lod, original)
    name = "M_OldRoom" if piece == "OldKitchen" else "M_OldLitter"
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    return [(mesh, Matrix.Identity(4))]


def finish_joinery(mesh, item):
    """Sample Brick's 2.4 m x 24 cm walnut strip at its physical scale.
    Split wide faces at plank boundaries so neither grain nor edge chips stretch.
    Keep the steelwork, bedding, leather, painted chairs and drawer trays.
    """
    piece = item["piece"]
    if piece not in {"Wardrobe", "DrawerChest", "Nightstand", "Bookcase", "Table",
                     "WoodCrate", "Bed", "BrickBossDesk", "BrickWoodChair"}:
        return mesh
    office = bpy.data.materials.get("M_BrickOffice") or bpy.data.materials.new("M_BrickOffice")
    slots = list(mesh.materials)
    if office not in slots:
        slots.append(office)
    walnut = slots.index(office)
    uv = mesh.uv_layers[0].data
    normals = mesh.corner_normals
    coords, faces, texels, shades, directions, materials = [], [], [], [], [], []
    offset = (item["x"]*.33 + item["y"]*.17) % 1

    def emit(points, index, mapped, tint):
        if len(points)<3:
            return
        faces.append(list(range(len(coords),len(coords)+len(points))))
        coords.extend(p for p,n in points)
        directions.extend(n for p,n in points)
        texels.extend(mapped)
        materials.append(index)
        shades.extend([(*tint,1)]*len(points))

    def clip(points, axis, limit, sign):
        out = []
        for i,(p,n) in enumerate(points):
            q,m = points[i-1]
            a,b = sign*(p[axis]-limit),sign*(q[axis]-limit)
            # A chair leg can end exactly on the 214 mm seam in decimal coordinates.
            # Snap the classification, retaining the original vertex and its normal.
            if abs(a)<1e-6: a=0
            if abs(b)<1e-6: b=0
            if a*b<0:
                t = a/(a-b)
                out.append((p.lerp(q,t),n.lerp(m,t).normalized()))
            if a>=0:
                out.append((p,n))
        return out

    for face in mesh.polygons:
        loops = list(face.loop_indices)
        points = [(mesh.vertices[mesh.loops[i].vertex_index].co.copy(), normals[i].vector.copy()) for i in loops]
        original = [tuple(uv[i].uv) for i in loops]
        u,v = (sum(pair[k] for pair in original)*1024/len(loops) for k in (0,1))
        row = 1024-v
        # Permanent closed assemblies never expose the trays or runners.
        if piece in {"DrawerChest", "Nightstand"}:
            if (u<390 and 665<row<916) or 910<row<976:
                continue
            if "_Drawer" in mesh.name.replace("SM_DrawerChest","") and face.center.x>.03:
                continue
        wood = row<662 or (u>390 and 670<row<782)
        if piece=="Bed":
            wood = (u<645 and 514<row<726) or (u>512 and 730<row<880)
        elif piece=="WoodCrate":
            wood = u<448 and 484<row<986
        elif piece.startswith("Brick"):
            wood = row<104
        if not wood or max(abs(x) for x in face.normal)<.999:
            edge = 782<row<802 and piece in {"Wardrobe","DrawerChest","Nightstand","Bookcase","Table"}
            emit(points,face.material_index,original,(.55,.39,.32) if edge else (1,1,1))
            continue
        fixed = max(range(3),key=lambda a:abs(face.normal[a]))
        axes = [a for a in range(3) if a!=fixed]
        def extent(a):
            values = [p[a] for p,n in points]
            return max(values)-min(values)
        along,across = sorted(axes,key=extent,reverse=True)
        if fixed==2 and piece in {"Table","BrickBossDesk","Bookcase","Nightstand","DrawerChest"} and extent(1)>.15:
            along,across = 1,0
        if fixed!=2 and piece in {"Wardrobe","DrawerChest","Nightstand","Bookcase"} and extent(2)>.12:
            along,across = 2,1-fixed
        if piece=="WoodCrate" and fixed!=2 and extent(1-fixed)>.15:
            along,across = 1-fixed,2
        lo,hi = (fn(p[across] for p,n in points) for fn in (min,max))
        for band in range(math.floor(lo/.214),math.floor(hi/.214)+1):
            start = band*.214
            part = clip(clip(points,across,start,1),across,start+.214,-1)
            if len(part)<3 or (part[1][0]-part[0][0]).cross(part[2][0]-part[0][0]).length<1e-9:
                continue
            mapped = [(offset+.317*band+p[along]/2.4,1-(5+(p[across]-start)*425)/1024) for p,n in part]
            tint = (.94,.86,.78) if piece=="WoodCrate" else (1,.99,.96)
            emit(part,walnut,mapped,tint)

    result = bpy.data.meshes.new(mesh.name+"_Walnut")
    result.from_pydata(coords,[],faces)
    for slot in slots:
        result.materials.append(slot)
    for face,index in zip(result.polygons,materials):
        face.material_index=index
        face.use_smooth=True
    layer = result.uv_layers.new(name="UVMap")
    for entry,value in zip(layer.data,texels):
        entry.uv=value
    colours = result.color_attributes.new("Color","BYTE_COLOR","CORNER")
    for entry,value in zip(colours.data,shades):
        entry.color=value
    result.normals_split_custom_set(directions)
    return result


def transformed_objects(item, lod, cache):
    if item["piece"] == "BrickPizzaBoxes" and item["x"] == -19.45:
        item = dict(item, x=-19.31, y=8.62, z=.94)  # Clear the red toolbox and vice.
    if item["piece"] == "BrickLowWall":
        return []
    if item["piece"] == "OldDoorInner" and (item["x"], item["y"]) == (-16.2, -5.8):
        # Swing into storage from the opposite jamb, clear of the bedroom leaf.
        item = dict(item, x=-17.8, y=-5.6, face=180)
    source = ROOT / item["path"].format(item["piece"], lod)
    assert source.exists(), source
    key = (str(source), lod)
    if key not in cache:
        cache[key] = (repair_fixture(item["piece"], lod) if item["piece"] in
                      {"OldBoxOpen", "OldBoxShut", "OldKitchen"} else imported_templates(source))
    templates = cache[key]
    rotation = math.radians(float(item["face"]) + 90.0 - float(item.get("open", 0)))
    placement = (Matrix.Translation((float(item["x"]), Y_SHIFT - float(item["y"]), float(item["z"])))
                 @ Matrix.Rotation(rotation, 4, "Z")
                 @ Matrix.Diagonal((float(item.get("scale", 1.0)),) * 3 + (1.0,)))
    if item["piece"] == "BrickPizzaOpen":
        # The source rests on the open lid. Seat the broad underside on the support plane.
        top = max((matrix @ v.co).z for mesh, matrix in templates for v in mesh.vertices)
        placement = placement @ Matrix.Translation((0, 0, top)) @ Matrix.Rotation(math.pi, 4, "X")
    meshes = []
    for template, source_matrix in templates:
        # Only the visual batch is closed. Gameplay volumes stay in BrickSet.
        if ((item["piece"]=="Wardrobe" and "_Fittings" in template.name) or
                (item["piece"]=="Fridge" and "_Glass" in template.name)):
            continue
        obj = bpy.data.objects.new(f"{item['piece']}_LOD{lod}", template.copy())
        bpy.context.scene.collection.objects.link(obj)
        colour_mesh(obj.data, item["piece"])
        original = obj.data
        obj.data = finish_joinery(original, item)
        if original != obj.data:
            bpy.data.meshes.remove(original)
        obj.matrix_world = placement @ source_matrix
        obj.data.transform(obj.matrix_world)
        obj.matrix_world = Matrix.Identity(4)
        meshes.append(obj)
    return meshes


def join_bucket(name, objects, lod):
    assert objects, f"No geometry for {name} LOD{lod}"
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = f"SM_Brick{name}_LOD{lod}"
    result.data.name = result.name
    result.location = (0, 0, 0)
    result.rotation_euler = (0, 0, 0)
    result.scale = (1, 1, 1)
    bpy.ops.object.select_all(action="DESELECT")
    result.select_set(True)
    bpy.context.view_layer.objects.active = result
    target = HERE / "fbx" / f"{result.name}.fbx"
    bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={"MESH"},
                             mesh_smooth_type="OFF", use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", colors_type="LINEAR")
    tris = sum(len(poly.vertices) - 2 for poly in result.data.polygons)
    box = [[round(min(v.co[i] for v in result.data.vertices), 3) for i in range(3)],
           [round(max(v.co[i] for v in result.data.vertices), 3) for i in range(3)]]
    return {"file": target.name, "triangles": tris, "bounds": box,
            "materials": sorted({slot.material.name for slot in result.material_slots if slot.material})}


def export_moving(lod):
    """The leaf and the four garage sections in the axes the street uses for its doors:
    pivot at the hinge or at the middle of the lower edge, X along the wall and Y out of the house."""
    folder = SRC / "modelo/pecas"
    result = {}
    for piece in ("BrickDoor", "BrickGarageDoor"):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(folder / piece / f"SM_{piece}_LOD{lod}.glb"))
        added = [obj for obj in bpy.data.objects if obj not in before]
        canonicalize_materials([obj for obj in added if obj.type == "MESH"])
        for obj in [o for o in added if o.type == "MESH"]:
            section = int(obj.name.split("Panel")[1][0]) if "Panel" in obj.name else None
            mesh = obj.data.copy()
            mesh.transform(Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, -.65*(section or 0)), (0, 0, 0, 1))) @ obj.matrix_world)
            # Meet adjacent sections on the hinge line, retaining sill and header clearance.
            if section is not None:
                for vertex in mesh.vertices:
                    if section > 0 and abs(vertex.co.z - .003) < 1e-5:
                        vertex.co.z = 0.
                    if section < 3 and abs(vertex.co.z - .647) < 1e-5:
                        vertex.co.z = .65
            mesh.flip_normals()
            colour_mesh(mesh, piece)
            fresh = bpy.data.objects.new("Moving", mesh)
            bpy.context.scene.collection.objects.link(fresh)
            name = "_Door" if section is None else f"_Gate_Section{section+1}"
            result[name] = join_bucket(name, [fresh], lod)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    return result


def copy_texture_maps(materials):
    roots = [ROOT / "output", ROOT / "Assets"]
    index = defaultdict(list)
    for root in roots:
        for path in root.rglob("T_*.png"):
            for tag in ("_BaseColor", "_Normal", "_ORM"):
                if path.stem.endswith(tag):
                    index[(path.stem[2:-len(tag)], tag)].append(path)
    (HERE / "tex").mkdir(exist_ok=True)
    selected = {}
    for material in sorted(materials):
        assert material.startswith("M_"), material
        family = material[2:].split(".")[0]
        for tag in ("BaseColor", "Normal", "ORM"):
            candidates = index.get((family, f"_{tag}"), [])
            assert candidates, f"No T_{family}_{tag}.png found"
            source = candidates[0]
            target = HERE / "tex" / source.name
            if not target.exists():
                shutil.copy2(source, target)
            selected[f"{family}_{tag}"] = str(source.relative_to(ROOT))
    return selected


def main():
    places = json.loads(PLACES.read_text(encoding="utf-8"))
    (HERE / "fbx").mkdir(exist_ok=True)
    (HERE / "plan").mkdir(exist_ok=True)
    kept = [item for item in places if item["piece"] != "BrickLowWall" and (not item.get("door") or item["piece"] == "OldDoorInner") and
            not item["piece"].startswith("BrickGarageDoor") and
            item["piece"] != "SmallSafe" and
            not (item["piece"] in GARAGE_NAMES and "bairro/garagem/" in item["path"])]
    if "--props-only" in sys.argv:
        manifest = HERE / "plan/build.json"
        report = json.loads(manifest.read_text())
        report["static_placements"] = len(kept)
        for lod in range(3):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            cache, objects = {}, []
            for item in kept:
                if bucket(item) == "_Props":
                    objects.extend(transformed_objects(item, lod, cache))
            result = join_bucket("_Props", objects, lod)
            previous = report["buckets"]["_Props"][f"LOD{lod}"]
            assert result["materials"] == previous["materials"], result
            assert result["bounds"] == previous["bounds"], result
            report["buckets"]["_Props"][f"LOD{lod}"] = result
        manifest.write_text(json.dumps(report, indent=2))
        print("BRICK_PROPS PASS")
        return
    all_materials = set()
    for item in kept:
        document = read_glb(ROOT / item["path"].format(item["piece"], 0))
        all_materials.update(entry["name"] for entry in document.get("materials", []) if entry.get("name"))
    texture_sources = copy_texture_maps(all_materials)
    reports, moving = {}, {}
    for lod in range(3):
        groups = defaultdict(list)
        cache = {}
        for item in kept:
            groups[bucket(item)].extend(transformed_objects(item, lod, cache))
        for name in BUCKETS:
            reports.setdefault(name, {})[f"LOD{lod}"] = join_bucket(name, groups[name], lod)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        for name, report in export_moving(lod).items():
            moving.setdefault(name, {})[f"LOD{lod}"] = report
    manifest = {"source": str(PLACES.relative_to(ROOT)), "y_shift": Y_SHIFT,
                "placements": len(places), "static_placements": len(kept),
                "buckets": reports, "moving": moving, "dynamic_door_placements": sum(bool(item.get("door")) and item["piece"] != "OldDoorInner" for item in places),
                "interactive_model_placements": [item for item in places if item["piece"] in INTERACTIVE_MODELS],
                "external_garage_assets": sorted({item["piece"] for item in places
                    if item["piece"] in GARAGE_NAMES and "bairro/garagem/" in item["path"]}),
                "texture_sources": texture_sources}
    (HERE / "plan/build.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("BRICK_BUILD PASS", manifest["static_placements"], "static placements", len(reports), "FBX families")


if __name__ == "__main__":
    main()

