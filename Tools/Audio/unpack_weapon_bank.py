"""Decode Assets/Equipment/Weapons/*/Audio/Bank/*.flac to output/weapon-bank/<ID>/*.wav for import_weapon_bank.py."""
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
files = sorted((ROOT / "Assets/Equipment/Weapons").glob("*/Audio/Bank/*.flac"))
for source in files:
    data, rate = sf.read(source, dtype="int16")
    target = ROOT / "output/weapon-bank" / source.parents[2].name / f"{source.stem}.wav"
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, data, rate, subtype="PCM_16")
print(f"unpacked {len(files)}")
