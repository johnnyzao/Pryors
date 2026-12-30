"""Import the approved sounds of the thirteen firearms from Assets/Equipment/Weapons/<ID>/Audio/Bank.

UnrealEditor-Cmd.exe Pryors.uproject -run=pythonscript -script=<this file> -NullRHI -unattended -nosplash -nop4 -NoSound -NoLiveCoding
Files that end in World_<n> are mono and go to Sound. The others are stereo and go to Sound/Own.
Add -only=KA47 or -only=T45,LB6 for some weapons, -cue=Case for one kind of sound, and -BankVerify to only compare the packages with the sources (±1 step).
"""
from pathlib import Path
import re
import tempfile
import time

import unreal as ue

ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
WEAPONS = "MK4A PX9S R880 AWX KA47 MX7 GR12 VX9 DesertHawk R38 T45 LB6 G200".split()
LINE = ue.SystemLibrary.get_command_line()
VERIFY = "-bankverify" in LINE.lower()
ONLY = re.search(r"-only=([\w,]+)", LINE)
CUE = re.search(r"-cue=(\w+)", LINE)
if ONLY:
    WEAPONS = [w for w in WEAPONS if w in ONLY[1].split(",")]
if not WEAPONS:
    raise ValueError("Unknown weapon in -only")
LIB = ue.EditorAssetLibrary


def pcm(path):
    import wave
    with wave.open(str(path), "rb") as clip:
        assert clip.getsampwidth() == 2 and clip.getframerate() == 48000, path
        return clip.getnchannels(), memoryview(clip.readframes(clip.getnframes())).cast("h").tolist()


count = 0
with tempfile.TemporaryDirectory(prefix="weapon-bank-", dir=ROOT / "output") as temp:
    for weapon in WEAPONS:
        # Tools/Audio/unpack_weapon_bank.py writes the WAV files: the editor's Python has no FLAC reader.
        for source in sorted((ROOT / "output/weapon-bank" / weapon).glob("*.wav")):
            cue, take = re.fullmatch(rf"{weapon}_(\w+)_(\d+)", source.stem).groups()
            if CUE and cue != CUE[1]:
                continue
            world = cue.endswith("World")
            folder = f"/Game/Pryors/Equipment/Weapons/{weapon}/Sound" + ("" if world else "/Own")
            name = f"Weapon_{weapon}_{cue.removesuffix('World')}_{take}"
            if not VERIFY:
                task = ue.AssetImportTask()
                for key, value in dict(filename=str(source), destination_path=folder, destination_name=name, automated=True,
                                       save=False, replace_existing=True, replace_existing_settings=True).items():
                    task.set_editor_property(key, value)
                ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            sound = LIB.load_asset(f"{folder}/{name}")
            if not isinstance(sound, ue.SoundWave):
                raise RuntimeError(f"Missing {folder}/{name}")
            if not VERIFY:
                sound.set_sound_asset_compression_type(ue.SoundAssetCompressionType.BINK_AUDIO)
                for key, value in dict(compression_quality=90, loading_behavior=ue.SoundWaveLoadingBehavior.FORCE_INLINE,
                                       pitch=1.0, volume=1.0).items():
                    try:
                        sound.set_editor_property(key, value)
                    except Exception as error:
                        raise RuntimeError(f"{name}: {key}") from error
            out = Path(temp) / f"{name}.wav"
            export = ue.AssetExportTask()
            export.object, export.exporter, export.filename = sound, ue.SoundExporterWAV(), str(out)
            export.automated, export.prompt, export.replace_identical = True, False, True
            if not ue.Exporter.run_asset_export_task(export):
                raise RuntimeError(f"Export failed: {name}")
            (channels, expected), (got, actual) = pcm(source), pcm(out)
            if channels != (1 if world else 2) or got != channels or len(actual) != len(expected) or \
                    any(abs(a - b) > 1 for a, b in zip(actual, expected)):
                raise RuntimeError(f"PCM mismatch: {name}")
            out.unlink()
            # Another game or test may hold the package open for a while.
            for attempt in range(1 if VERIFY else 60):
                if VERIFY or LIB.save_loaded_asset(sound, only_if_is_dirty=False):
                    break
                time.sleep(2)
            else:
                raise RuntimeError(f"Cannot save {name}")
            count += 1
if not count:
    raise RuntimeError("Run Tools/Audio/unpack_weapon_bank.py first")
ue.log(f"WEAPON_BANK PASS count={count} verify_only={VERIFY}")
