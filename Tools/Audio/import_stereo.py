"""Import the bank Assets/Shared/Audio/Stereo. Run through the pythonscript commandlet, or with -StereoVerify to check the disk assets."""
import json
import re
from pathlib import Path
import tempfile
import wave
import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
BANK = ROOT / "Assets/Shared/Audio/Stereo"
verify_only = "-stereoverify" in ue.SystemLibrary.get_command_line().lower()
bank = json.loads((BANK / "bank.json").read_text(encoding="utf-8"))
# Restrict a small addition to its own files, preserving unrelated packages.
selection = re.search(r"(?:^|\s)-StereoPrefix=([^\s]+)", ue.SystemLibrary.get_command_line(), re.I)
prefix = selection.group(1) if selection else ""
if prefix:
    bank = {file: entry for file, entry in bank.items() if file.startswith(prefix)}
    if not bank:
        raise ValueError(f"No stereo files for {prefix}")
KEPT = "looping volume pitch loading_behavior virtualization_mode priority sound_class_object".split()
library = ue.EditorAssetLibrary


def pcm(path):
    with wave.open(str(path), "rb") as stream:
        if stream.getsampwidth() != 2 or not stream.getnframes():
            raise ValueError(f"Expected PCM16: {path}")
        return stream.getparams()[:3], memoryview(stream.readframes(stream.getnframes())).cast("h")


def check(sound, source, folder):
    path = folder / f"{sound.get_name()}.wav"
    task = ue.AssetExportTask()
    task.object, task.exporter, task.filename = sound, ue.SoundExporterWAV(), str(path)
    task.automated, task.prompt = True, False
    if not ue.Exporter.run_asset_export_task(task):
        raise RuntimeError(f"Cannot export {sound.get_name()}")
    (kind, expected), (got, actual) = pcm(source), pcm(path)
    # UE 5.9 converts through float on WAV export.
    if kind != got or len(expected) != len(actual) or any(abs(a - b) > 1 for a, b in zip(expected, actual)):
        raise ValueError(f"PCM mismatch: {sound.get_name()} {kind} {got}")
    path.unlink()


tools = ue.AssetToolsHelpers.get_asset_tools()
with tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="stereo-pcm-") as temp:
    for file, entry in bank.items():
        package, like = entry["package"], entry["like"]
        name = package.rsplit("/", 1)[1]
        if not verify_only:
            model = library.load_asset(like)
            if not isinstance(model, ue.SoundWave):
                raise TypeError(like)
            kept = {key: model.get_editor_property(key) for key in KEPT}
            compression = model.get_sound_asset_compression_type()
            task = ue.AssetImportTask()
            for key, value in dict(filename=str(BANK / file), destination_path=package.rsplit("/", 1)[0], destination_name=name,
                                   automated=True, replace_existing=True, save=False).items():
                task.set_editor_property(key, value)
            tools.import_asset_tasks([task])
            sound = library.load_asset(package)
            for key, value in kept.items():
                sound.set_editor_property(key, value)
            sound.set_sound_asset_compression_type(compression)
        sound = library.load_asset(package)
        if not isinstance(sound, ue.SoundWave):
            raise TypeError(package)
        check(sound, BANK / file, Path(temp))
        if not verify_only and not library.save_loaded_asset(sound, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {name}")
ue.log(f"STEREO_BANK PASS count={len(bank)} verify_only={verify_only}")
