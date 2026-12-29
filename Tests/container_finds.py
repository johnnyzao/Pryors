"""python Tools/RunTest.py -n 1 -- python -B Tests/container_finds.py --development"""
from pathlib import Path
import re
import tempfile
import open_bay as bay


def run():
    bay.folder = Path(tempfile.mkdtemp(prefix="container-finds-", dir=bay.OUTPUT))
    print(bay.folder, flush=True)
    try:
        bay.start("stock", "/Game/Pryors/Maps/PortoGaia?Profile=0",
                  "-ContainerFindsTest", "-FixedSeed", "-multiprocess", "-NoSaveConfig",
                  "-NoAssetRegistryCacheWrite", "-NoMCP")
        line = bay.wait("stock", "PRYORS_CONTAINER_FINDS ", 300)
        values = {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line)}
        assert values["sites"] == 10 and values["errors"] == 0, line
        assert values["goods"] > 0 and values["kinds"] > 0, line
        print("PASS", line, flush=True)
    finally:
        for process in bay.sessions.values():
            if process.poll() is None:
                process.terminate()
            process.wait(30)


if __name__ == "__main__":
    run()
