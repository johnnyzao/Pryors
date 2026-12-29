"""Fit selected landmarks together in Unreal. Shared saves require a verified trial."""
import hashlib
import importlib
import importlib.util
import json
import os
import runpy
from pathlib import Path
import sys
import traceback

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / 'Tools'), str(ROOT / 'Assets/Maps/PortoGaia/River/Laundry')]
MAP = '/Game/Pryors/Maps/PortoGaia'
TEST = '/Game/Pryors/Maps/PortoCombinedB/PortoGaia' if os.getenv('PORTO_BATCH_SECOND') else '/Game/Pryors/Maps/PortoCombined/PortoGaia'
FILE = ROOT / 'Content/Pryors/Maps/PortoGaia.umap'
OUT = Path(os.environ['PORTO_BATCH_OUT'])
EDITOR = ue.EditorLoadingAndSavingUtils
ACT = ue.get_editor_subsystem(ue.EditorActorSubsystem)
NAMES = {19:'porto_19_arrabida',20:'porto_20_infante',21:'porto_21_maria_pia',
         24:'porto_24_boavista',26:'porto_26_mural',29:'install_laundry',30:'porto_30_panel'}
ORDER = [1,2,3,4,5,8,9,10,11,12,13,14,18,22,23,15,16,17,19,20,21,6,7,24,25,26,27,28,29,30,31,32,33]
if os.getenv('PORTO_BATCH_SECOND'):
    NAMES[19] = 'porto_19_links'


def fingerprint():
    return [FILE.stat().st_mtime_ns, hashlib.sha256(FILE.read_bytes()).hexdigest()]


def load(level):
    world = EDITOR.load_map(level)
    assert world and world.get_path_name().startswith(level + '.'), level
    return world


def tagged(tag):
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(tag)]


def prepare(i):
    m = importlib.import_module(NAMES.get(i, f'porto{i:02}'))
    exists = ue.EditorAssetLibrary.does_asset_exist
    if i == 17 and not exists(m.MESH):
        m.build()
    if i == 3:
        assert exists(m.MESH), 'Clerigos import pending'
    if i == 1 and not exists(m.TARGET+'Ground'):
        m.import_models()
    if i == 5 and not exists(m.MESH):
        runpy.run_path(str(ROOT/'Assets/Environments/SaoBento/import_unreal.py'),run_name='__main__')
    if i == 18 and not exists(m.PACKAGE+'/SM_BeiraRio'):
        m.import_assets()
    if i == 32 and not exists(m.MESH):
        m.import_models()
    if i == 15:
        assert hasattr(ue,'PryorsFunicular'), 'Requires the new Development build'
        if not exists(m.DEST+'/SM_GuindaisLine'):
            m.build()
    if i == 21:
        m.test = runpy.run_path(str(ROOT/'Tests/porto21.py'))
    if i == 7 and not exists(m.DEST+'/SM_Cabin'):
        m.build()
    if i == 33 and not any((ROOT/'Content/Pryors/Art/PortoGaia/StreetFestival').glob('SM_Festival*.uasset')):
        m.build()
    if i == 4 and not exists(m.MESH):
        import import_cathedral
        import_cathedral.run()
    if i == 8 and not all(exists(m.ASSET+str(k)) for k in m.DATA):
        m.run()
    if i == 11 and os.getenv('PORTO_BATCH_SECOND'):
        assert exists(m.MESH), 'Waiting for the separate library import'
    elif i in (10,11,12) and not exists(m.MESH):
        m.import_model()
    if i == 16:
        if not exists(m.MESH):
            m.build()
        spec = importlib.util.spec_from_file_location('wall_test', ROOT / 'Tests/porto16.py')
        m.test = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m.test)
    return m


def place(i, m, world):
    if i == 7:
        if os.getenv('PORTO_BATCH_SECOND'):
            ground, = [a for a in tagged('Porto01') if a.get_actor_label() == 'Porto01_Ground']
            if not ground.actor_has_tag('GaiaCableReady'):
                ground.set_editor_property('tags', list(ground.get_editor_property('tags')) + [ue.Name('GaiaCableReady')])
        return
    if i == 24:
        m.install(ue)
    elif i == 31:
        m.install(proxy=True)
    elif i == 29:
        assert len(m.place()) == 3
        if os.getenv('PORTO_BATCH_SECOND'):
            import install_city_lines
            install_city_lines.place_city()
    elif i == 26:
        before = m.survey(world)
        m.install()
        assert m.survey(world) == before
    elif i == 16:
        m.floors = m.test.routes(world)
        m.install()
    else:
        (getattr(m, 'place', None) or m.install)()


def verify(i, m, world):
    if i == 16:
        assert m.test.check_loaded(world) == m.floors
    elif i == 21:
        m.test['validate']()
    elif i == 24:
        assert not m.verify(ue)
    elif i in (7,22):
        m.verify()
        if i == 7 and os.getenv('PORTO_BATCH_SECOND'):
            ground, = tagged('GaiaCableReady')
            assert ground.get_actor_label() == 'Porto01_Ground'
    elif i == 26:
        actor, = tagged('Porto26')
        assert actor.static_mesh_component.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert m.survey(world)[1] == [0,0,0]
    elif i == 29:
        rows = m.supports()
        assert len(rows) == 3
        m.verify(rows)
        if os.getenv('PORTO_BATCH_SECOND'):
            import install_city_lines
            install_city_lines.verify(install_city_lines.supports())
    else:
        assert m.verify(world) is not False


def run():
    baseline = fingerprint()
    token = os.environ.get('PORTO_BATCH_SAVE')
    chosen = set(map(int, os.environ['PORTO_BATCH_IDS'].split(',')))
    if not token and os.environ.get('PORTO_BATCH_EXTRA'):
        chosen.update(map(int,os.environ['PORTO_BATCH_EXTRA'].split(',')))
    assert chosen and chosen.issubset(ORDER) and (30 not in chosen or 13 in chosen)
    if token:
        trial = json.loads((OUT/'trial.json').read_text())
        assert trial.get('level', '/Game/Pryors/Maps/PortoCombined/PortoGaia') == TEST
        assert token == baseline[1] and baseline == trial['baseline']
        assert chosen <= set(trial['passed']) and not chosen.intersection(map(int, trial['failed']))
        if 26 in chosen:
            mural = ROOT/'Content/Pryors/Art/PortoGaia/Mural26/T_Mural26.uasset'
            assert hashlib.sha256(mural.read_bytes()).hexdigest() == '5b25e542a81bba0f5fe5d4e218729f283dc403bb3baaa73daafffba2ef7128e9'
    modules, failed = {}, {}

    def reject(i):
        failed[i] = traceback.format_exc()
        ue.log_warning(f'CENTRAL FAILED {i} {failed[i]}')
        if token:
            raise RuntimeError(f'Stop before shared save: {i}')
        modules.pop(i, None)
        if i == 13:
            modules.pop(30, None)
            chosen.discard(30)

    ue.SystemLibrary.execute_console_command(None, 'Editor.AsyncStaticMeshCompilation 0')
    for i in ORDER:
        if i in chosen:
            try:
                modules[i] = prepare(i)
            except Exception:
                reject(i)
    while modules:
        assert fingerprint() == baseline
        world = load(MAP)
        if not token:
            assert EDITOR.save_map(world, TEST)
            world = load(TEST)
        try:
            for i, m in modules.items():
                ue.log(f'CENTRAL PLACE {i}')
                place(i, m, world)
                if not token:
                    place(i, m, world)
                verify(i, m, world)
        except Exception:
            reject(i)
            continue
        ACT.select_nothing()
        assert len(tagged('Porto35')) == 5 and len(tagged('Porto34')) == 1
        assert fingerprint() == baseline
        level = MAP if token else TEST
        if token:
            assert tagged('Porto34')[0].static_mesh_component.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
            with (OUT/'before.umap').open('xb') as backup:
                backup.write(FILE.read_bytes())
            assert fingerprint() == baseline
        assert EDITOR.save_map(world, level)
        world = load(level)
        assert len(tagged('Porto35')) == 5 and len(tagged('Porto34')) == 1
        try:
            for i, m in modules.items():
                verify(i, m, world)
                ue.log(f'CENTRAL REOPEN PASS {i}')
        except Exception:
            reject(i)
            continue
        break
    report = dict(level=TEST, baseline=baseline, passed=list(modules), failed=failed, final=fingerprint())
    (OUT/('shared.json' if token else 'trial.json')).write_text(json.dumps(report, indent=2))
    ue.log(f'CENTRAL FINISHED {list(modules)}')


if __name__ == '__main__':
    run()
