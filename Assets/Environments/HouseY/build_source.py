"""Blender source from the same unscaled faces and UVs as the runtime meshes."""
from pathlib import Path
import math
import sys
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import HouseY
import quinta
import build_blender as studio

assets = quinta.lib.ENV
base = assets / "Shared/Town"
family_map = {
    "Granite":(base/"T_Town_Concrete",.68,(.31,.27,.25,1.)),
    "Render":(base/"T_Town_Plaster",1.85,(1.,.92,.79,1.)),
    "Roof":(base/"T_Town_RoofTile",2.,(.83,.43,.28,1.)),
    "Pavers":(base/"T_Town_Paving",2.5,(.93,.84,.73,1.)),
    "Oak":(assets/"Homes/First/tex/T_OldBoards",2.7,(.90,.82,.78,1.))
}
original = studio.material


def material(key):
    family = key.split(":")[0]
    if family not in family_map:
        return original(key)
    if family in studio.mats:
        return studio.mats[family]
    prefix, size, tint = family_map[family]
    mat = studio.mats[family] = bpy.data.materials.new(family)
    mat.use_nodes = True
    tree = mat.node_tree
    b = tree.nodes["Principled BSDF"]
    tex = tree.nodes.new("ShaderNodeTexCoord")
    scale = tree.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1./size
    tree.links.new(tex.outputs["Object"],scale.inputs[0])
    def channel(name):
        img = tree.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(prefix)+"_"+name+".png",check_existing=True)
        img.image.colorspace_settings.name = "sRGB" if name=="BaseColor" else "Non-Color"
        img.projection = "BOX"
        img.projection_blend = .14
        tree.links.new(scale.outputs[0],img.inputs[0])
        return img.outputs[0]
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.
    mix.inputs[2].default_value = tint
    tree.links.new(channel("BaseColor"),mix.inputs[1])
    tree.links.new(mix.outputs[0],b.inputs["Base Color"])
    if Path(str(prefix)+"_ORM.png").exists():
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(channel("ORM"),split.inputs[0])
        tree.links.new(split.outputs[1],b.inputs["Roughness"])
        tree.links.new(split.outputs[2],b.inputs["Metallic"])
    if Path(str(prefix)+"_Normal.png").exists():
        normal = tree.nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value=.65
        tree.links.new(channel("Normal"),normal.inputs["Color"])
        tree.links.new(normal.outputs[0],b.inputs["Normal"])
    return mat


studio.material = material
for part in HouseY.MESHES:
    for i,faces in enumerate(quinta.build(part)):
        obj=studio.create(faces,i,part)
        # Re-project the hard surface faces in metres for external baking.
        layer=obj.data.uv_layers.active
        for face in obj.data.polygons:
            key=obj.data.materials[face.material_index].name
            if key not in family_map:
                continue
            size=family_map[key][1]
            for j in face.loop_indices:
                p=obj.data.vertices[obj.data.loops[j].vertex_index].co
                layer.data[j].uv=((p.y if abs(face.normal.x)>.8 else p.x)/size,
                                  (p.y if abs(face.normal.z)>.8 else p.z)/size)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HouseY.HERE/"HouseY.blend"),compress=True)
print("HOUSE Y BLENDER PASS",flush=True)
