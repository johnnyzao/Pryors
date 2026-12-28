"""Import four neutral field trial inventory textures. Use -CheckInventoryIcons on a fresh process for readback."""
import hashlib
from pathlib import Path
import struct
import unreal as ue

ROOT = Path(__file__).resolve().parent
DEST = "/Game/Pryors/Art/Clay/HUD/Inventory/Weapons/V3Adaptive"
NAMES = tuple("T_Weapon_" + model + "_Trial" for model in ("R38", "T45", "LB6", "G200"))
SETTINGS = {
    "compression_settings": ue.TextureCompressionSettings.TC_EDITOR_ICON,
    "lod_group": ue.TextureGroup.TEXTUREGROUP_UI,
    "mip_gen_settings": ue.TextureMipGenSettings.TMGS_NO_MIPMAPS,
    "never_stream": True,
    "srgb": True,
}
VERIFY = "-checkinventoryicons" in ue.SystemLibrary.get_command_line().lower()


def require(condition, detail):
    if not condition:
        raise RuntimeError("TRIAL_ICONS " + str(detail))


def readback(name, configure=False):
    target = DEST + "/" + name
    texture = ue.EditorAssetLibrary.load_asset(target)
    require(isinstance(texture, ue.Texture2D), target)
    require(texture.get_path_name() == target + "." + name, target)
    size = (texture.blueprint_get_size_x(), texture.blueprint_get_size_y())
    require(size == (512, 256), (target, size))
    if configure:
        for key, value in SETTINGS.items():
            texture.set_editor_property(key, value)
        require(ue.EditorAssetLibrary.save_loaded_asset(texture, False), target)
    for key, value in SETTINGS.items():
        actual = texture.get_editor_property(key)
        require(actual == value, (target, key, actual, value))
    if not configure:
        ue.log(f"TRIAL_ICON_READ {target} 512x256 TC_EDITOR_ICON UI sRGB no_mips never_stream")


def main():
    if not VERIFY:
        jobs = []
        for name in NAMES:
            source = ROOT / "Textures" / (name + ".png")
            data = source.read_bytes()
            require(data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", source)
            require(struct.unpack(">IIBB", data[16:26]) == (512, 256, 8, 6), source)
            ue.log(f"TRIAL_ICON_SOURCE {name} sha256={hashlib.sha256(data).hexdigest()}")
            task = ue.AssetImportTask()
            for key, value in dict(filename=str(source), destination_path=DEST, destination_name=name,
                                   automated=True, save=False, replace_existing=True,
                                   replace_existing_settings=True).items():
                task.set_editor_property(key, value)
            jobs.append(task)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks(jobs)
        for name, task in zip(NAMES, jobs):
            target = DEST + "/" + name
            paths = [str(p) for p in task.get_editor_property("imported_object_paths")]
            require(len(paths) == 1 and paths[0] in (target, target + "." + name), (name, paths))
        for name in NAMES:
            readback(name, configure=True)
    for name in NAMES:
        readback(name)
    ue.log(f"TRIAL_ICONS PASS {'verified' if VERIFY else 'imported'} 4 textures")


main()
