"""Run through the Unreal test queue with a renderer and -ExecutePythonScript."""
from pathlib import Path
import runpy
import sys
import unreal as ue

sys.dont_write_bytecode = True
home = Path(__file__).resolve().parent
for part in ('Exterior', 'Interior'):
    script = home / part / f'import_{part.lower()}.py'
    runpy.run_path(str(script), run_name='__main__')
    path = '/Game/Pryors/Environments/CedarEstate/SM_' + part
    mesh = ue.EditorAssetLibrary.load_asset(path)
    assert mesh and mesh.get_num_triangles(0) > 0, path
    box = mesh.get_bounding_box()
    count = len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))
    assert count > 0, part
    ue.log(f'CEDAR {part} triangles={mesh.get_num_triangles(0)} boxes={count} min={box.min.to_tuple()} max={box.max.to_tuple()}')
ue.log("CEDAR IMPORT PASS")
