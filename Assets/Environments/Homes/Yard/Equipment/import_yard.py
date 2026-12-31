"""Run with the queued Unreal editor, -ExecutePythonScript and -RenderOffscreen."""
from pathlib import Path
import json
import unreal as u
root=Path(__file__).resolve().parent
helpers=Path(__file__).resolve().parents[5]/'.agents/skills/pryors-decor/scripts/import_prop.py'
exec(helpers.read_text(encoding='utf-8').split('folders = [Path')[0])
piece(root)
base='/Game/Pryors/Environments/Homes/Yard/'
bounds=json.loads((root/'prop.json').read_text())['bounds_cm']
assert len(bounds)==11
for name,expected in bounds.items():
    mesh=lib.load_asset(base+'SM_HomeYard_'+name)
    box=mesh.get_bounding_box()
    assert mesh.get_material(0).get_name()=='M_HomeYard'
    assert sm.get_lod_count(mesh)==3
    for actual,target in zip((box.min.to_tuple(),box.max.to_tuple()),expected):
        assert all(abs(a-t)<.1 for a,t in zip(actual,target)),(name,actual,target)
    u.log('YARD_BOUNDS PASS '+name)
for tag in ['M_HomeDrive','T_HomeDrive']:
    assert lib.does_asset_exist(base+tag)
u.log('YARD_EQUIPMENT PASS 11')
u.SystemLibrary.quit_editor()
