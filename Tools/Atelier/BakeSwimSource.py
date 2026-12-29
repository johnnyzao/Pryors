"""Extract the two approved Quaternius takes in Blender 4.5, without exporting a mesh.

blender --background --factory-startup --python-exit-code 1 --python Tools/Atelier/BakeSwimSource.py
The pinned local UAL1_Standard.fbx is installed by the animation skill's refresh_catalog.py --fetch.
"""
import hashlib
import json
from pathlib import Path
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
REVISION = "c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24"
FILE = Path.home() / ".cache/pryors/quaternius" / REVISION / "UAL1_Standard.fbx"
TAKES = ("Swim_Idle_Loop", "Swim_Fwd_Loop")
NAMES = ["pelvis", "spine_03", "neck_01", "Head"] + [
    joint + "_" + side for side in "lr" for joint in
    ("upperarm", "lowerarm", "hand", "middle_01", "index_01", "pinky_01", "thigh", "calf", "foot", "ball")]
# The FBX faces +Y, with the left arm on -X. PRYORS uses +X for the left arm.
FLIP = Matrix.Diagonal((-1., 1., 1.))


def capture(rig):
    points, rotations = [], []
    for name in NAMES:
        bone = rig.pose.bones[name]
        points.extend(FLIP @ (rig.matrix_world @ bone.head) * 100.)
        if name in ("pelvis", "spine_03", "Head"):
            rest = rig.matrix_world @ bone.bone.matrix_local
            delta = (rig.matrix_world @ bone.matrix @ rest.inverted()).to_3x3()
            q = (FLIP @ delta @ FLIP).to_quaternion()
            rotations.extend((q.x, q.y, q.z, q.w))
    return [round(x, 6) for x in points + rotations]


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(FILE), use_anim=True)
armature = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
scene = bpy.context.scene
fps = scene.render.fps / scene.render.fps_base
data = dict(revision=REVISION, source=FILE.name, sha256=hashlib.sha256(FILE.read_bytes()).hexdigest(),
            fps=fps, joints=NAMES, clips={})
for take in TAKES:
    action = next(a for a in bpy.data.actions if a.name.split("|")[-1] == take)
    armature.animation_data.action = action
    armature.animation_data.action_slot = action.slots[0]
    start, stop = map(round, action.frame_range)
    samples = []
    for i in range(start, stop + 1):
        scene.frame_set(i)
        samples.append(capture(armature))
    if max(s[2] for s in samples) > 20 or max(s[2] for s in samples) - min(s[2] for s in samples) < .1:
        raise ValueError(f"{take}: inactive action or unexpected units")
    data["clips"][take] = samples
    print(take, len(samples), fps)
(ROOT / "Assets/Characters/Motion/SwimSource.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
