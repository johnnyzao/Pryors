"""Reopen the private low span and sweep each route in Unreal."""
from pathlib import Path
from math import cos, sin, pi
import importlib.util
import unreal as u

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('infante', root / 'Tools/porto_20_infante.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def validate():
    trial = '/Game/Pryors/Maps/Porto20Low/PortoGaia'
    editor = u.EditorLoadingAndSavingUtils
    world = editor.load_map(b.LEVEL)
    assert world and editor.save_map(world, trial)
    world = editor.load_map(trial)
    b.install()
    b.install()
    assert editor.save_map(world, trial)
    world = editor.load_map(trial)
    b.verify(world)


if b.import_mesh(low=True):
    validate()
