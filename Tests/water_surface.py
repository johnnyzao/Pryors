"""Inspect saved water sheets without rendering or saving either city.

python -B Tools/RunTest.py -n 1 -- Tests/water_surface.py
"""
import itertools
import os
from pathlib import Path


def inspect_city(ue, city, expected_top):
    level = "/Game/Pryors/Maps/" + city
    if not ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level(level):
        raise RuntimeError("Cannot load " + level)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    candidates = 0
    sheets = []
    for actor in actors.get_all_level_actors():
        for component in actor.get_components_by_class(ue.HierarchicalInstancedStaticMeshComponent):
            material = component.get_material(0)
            if not material or material.get_path_name() != "/Game/Pryors/Art/Clay/M_wave.M_wave":
                continue
            mesh = component.get_editor_property("static_mesh")
            bounds = mesh.get_bounding_box()
            count = component.get_instance_count()
            candidates += count
            ue.log(f"WATER_GROUP {city} actor={actor.get_actor_label()} mesh={mesh.get_path_name()} "
                   f"instances={count} material={material.get_path_name()}")
            for index in range(count):
                transform = component.get_instance_transform(index, world_space=True)
                corners = [transform.transform_location(ue.Vector(*xyz)).to_tuple() for xyz in
                           itertools.product(*zip(bounds.min.to_tuple(), bounds.max.to_tuple()))]
                low = tuple(map(min, zip(*corners)))
                high = tuple(map(max, zip(*corners)))
                # Marina also uses the wave material on small props above the water.
                if min(high[i] - low[i] for i in (0, 1)) < 100000:
                    continue
                ue.log(f"WATER_SHEET {city} actor={actor.get_actor_label()} index={index} "
                       f"translation_cm={transform.translation.to_tuple()} rotation={transform.rotation.to_tuple()} "
                       f"scale={transform.scale3d.to_tuple()} min_cm={low} max_cm={high} top_cm={high[2]} "
                       f"collision={component.get_collision_enabled()}")
                sheets.append(high[2])
    ue.log(f"WATER_SUMMARY {city} candidates={candidates} sheets={len(sheets)}")
    if len(sheets) != 1 or abs(sheets[0] - expected_top) > .1:
        raise RuntimeError(f"{city} expected one sheet at {expected_top} cm, found {sheets}")


def launch():
    import hashlib
    import subprocess
    import tempfile
    from pryors_editor import launch_game
    from pryors_output import OUTPUT

    if not os.environ.get("PRYORS_IN_QUEUE"):
        raise SystemExit("Use python -B Tools/RunTest.py -n 1 -- Tests/water_surface.py")
    root = Path(__file__).resolve().parents[1]
    engine = Path(os.environ.get("UE_ROOT", "E:/EpicGames/UE_5.9"))
    OUTPUT.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="water-surface-", dir=OUTPUT))
    log = folder / "editor.log"
    print(log, flush=True)
    args = [str(engine / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"), str(root / "Pryors.uproject"),
            "-run=pythonscript", "-script=" + Path(__file__).resolve().as_posix(), "-NullRHI", "-unattended",
            "-nosplash", "-nop4", "-NoSound", "-NoLiveCoding", "-NoAnalytics", "-NoSteam", "-NoMCP",
            "-NoSaveConfig", "-NoAssetRegistryCacheWrite", "-multiprocess", "-NoCrashDialog",
            f"-UserDir={folder / 'user'}", f"-abslog={log}"]
    with launch_game(args, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                     creationflags=subprocess.CREATE_NO_WINDOW) as process:
        try:
            maps = root / "Content/Pryors/Maps"
            files = [process.pryors_module, maps / "PortoGaia.umap", maps / "Marina.umap"]
            hashes = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}" for path in files]
            (folder / "inputs.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")
            code = process.wait(timeout=360)
        finally:
            if process.poll() is None:
                process.terminate()
    text = log.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if "WATER_" in line or "LogPython: Error:" in line:
            print(line)
    if code or "WATER_SURFACE PASS" not in text:
        raise SystemExit(f"Water inspection failed. See {log}")


if __name__ == "__main__":
    try:
        import unreal
    except ModuleNotFoundError:
        launch()
    else:
        inspect_city(unreal, "PortoGaia", -5)
        inspect_city(unreal, "Marina", -170)
        unreal.log("WATER_SURFACE PASS")
