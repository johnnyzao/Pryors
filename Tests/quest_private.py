"""Run via python Tools/RunTest.py -n 1 -- python -B Tests/quest_private.py --development."""
import re
import tempfile
import time
from pathlib import Path
import open_bay as bay


def check_line(who, pattern, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and bay.sessions[who].poll() is None:
        for line in reversed(bay.tail(who)):
            if re.search(pattern, line):
                print(line, flush=True)
                return
        time.sleep(.15)
    raise AssertionError((who, pattern, bay.tail(who)[-8:]))


def operation(who, mission, target):
    base = bay.folder / f"{who}.cmd.base"
    # Harbor vest, 73 safeguarded notes and one real lockpick packed for the next visit.
    packed = "264000000100000"
    base.write_text("0,0,0,0,128,0,7,0,0,0,0,0,0,73," + packed, encoding="ascii")
    record = bay.folder / f"{who}.cmd.campaign-local"
    if mission == 23:
        record.write_text(f"{1<<22},0,2,0,1", encoding="ascii")
    url = f"/Game/Pryors/Maps/TestZone?game=/Script/Pryors.PryorsHardcoreMode?Mission={mission}"
    if who == "ledger":
        url = "/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsLobbyMode"
    bay.start(who, url, "-HeistTest", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite")
    proc = bay.sessions[who]
    try:
        if who == "ledger":
            check_line(who, "PRYORS_LOBBY ready", 240)
            bay.send(who, "privatequest enter")
        check_line(who, "PRYORS_BLOCK bots=8", 240)
        bay.send(who, "privatequest read")
        check_line(who, "PRIVATE_QUEST action=read bots=8 ready=1")
        entered = base.read_text(encoding="utf-8-sig").split(",")
        assert len(entered) == 14 and entered[13] == "73" and entered[6] == "7", entered
        if target:
            for action in (f"target{target}", "ferry"):
                bay.send(who, "privatequest " + action)
                check_line(who, "PRIVATE_QUEST action=" + action)
        else:
            bay.send(who, "privatequest fail")
        check_line(who, "PRYORS_LOBBY ready", 150)
        if who == "ledger":
            path = bay.folder / f"{who}.log"
            deadline = time.monotonic() + 150
            while path.read_text(encoding="utf8", errors="replace").count("PRYORS_LOBBY ready") < 2:
                assert time.monotonic() < deadline, "Expected the return to Pipas"
                time.sleep(.2)
        saved = base.read_text(encoding="utf-8-sig").split(",")
        assert saved[0] == "0" and saved[13] == "73", saved
        if target:
            assert saved[6] == "7" and len(saved) == 15 and saved[14][:3] == "264", saved
        else:
            assert saved[6] == "0" and len(saved) == 14, saved
        if target:
            assert int(record.read_text(encoding="utf-8-sig").split(",")[0]) & (1 << mission)
        else:
            assert not record.exists()
        log = (bay.folder / f"{who}.log").read_text(encoding="utf8", errors="replace")
        assert "Fatal error:" not in log and "Ensure condition failed" not in log
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(30)


if __name__ == "__main__":
    assert bay.args.development
    bay.folder = Path(tempfile.mkdtemp(prefix="private-quests-", dir=bay.OUTPUT))
    print(bay.folder, flush=True)
    operation("ledger", 22, 2)
    operation("shipment", 23, 5)
    operation("death", 22, None)
    print("PASS both private extractions and failure")
