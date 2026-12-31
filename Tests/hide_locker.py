"""House D. Run with python Tools/RunTest.py -n 2 -- Tests/hide_locker.py --development."""
from pathlib import Path
import tempfile
import time
import re
import open_bay as bay

bay.folder = Path(tempfile.mkdtemp(prefix="house-d-locker-", dir=bay.OUTPUT))
print(bay.folder, flush=True)
# Use actual audio devices on both clients without changing global test defaults.
launch = bay.launch_game
def with_audio(args, **kwargs):
    return launch([a for a in args if a != "-NoSound"] + ["-AudioMixer", "-Unattended"], **kwargs)
bay.launch_game = with_audio
flags = ["-LockerTest", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite"]


def state(who, inside, own, near=None):
    token = "state" + str(time.monotonic_ns())
    bay.send(who, "locker " + token)
    for _ in range(60):
        lines = [s for s in bay.tail(who) if "LOCKER_TEST " + token in s]
        if lines:
            break
        time.sleep(.1)
    assert lines, (who, token)
    line = lines[-1]
    print(who, line, flush=True)
    assert f"inside={inside} hidden={inside} self={own}" in line
    if near is not None:
        assert f"near={near}" in line
    return line


def photo(who, name):
    src = bay.folder / (who + ".cmd.png")
    bay.send(who, "shot " + name)
    for _ in range(60):
        if src.exists() and src.stat().st_size:
            time.sleep(.25)
            src.rename(bay.folder / (name + ".png"))
            return
        time.sleep(.2)
    raise TimeoutError(name)


def hold(who, key, full=True, motion=None):
    delay = 1. if key == "check" else .28 if full else 0.
    bay.send(who, "locker " + key + " down", delay=delay + (.27 if motion and "leaving" in motion else .65 if key=="check" else .16 if motion else .39 if full else .14))
    if motion:
        photo("host", motion)
    bay.send(who, "locker " + key + " up", delay=.3)
    time.sleep(1.15 if full or motion else .4)


try:
    bay.start("host", "/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?listen?MaxPlayers=3?PryorsName=Host",
              *flags, f"-port={bay.args.port}", "-MULTIHOME=127.0.0.1", render=True)
    bay.wait("host", "PRYORS_TESTZONE_STATE .*humans=1", 180)
    bay.start("guest", bay.endpoint + "?Profile=0?PryorsName=Guest", *flags, render=True)
    for player in ("host", "guest"):
        bay.wait(player, "PRYORS_TESTZONE_STATE .*humans=2", 150)
    bay.send("host", "locker place")
    time.sleep(2)
    for player in ("host", "guest"):
        state(player, 0, 0, 1)
    photo("host", "closed")
    hold("guest", "use", False)
    state("host", 0, 0)
    hold("guest", "use", motion="entering")
    state("guest", 1, 1)
    state("host", 1, 0)
    photo("host", "occupied")
    photo("guest", "guest-inside")
    for selection, expected in (("sidearm", 1), ("primary", 0), ("sidearm", 1)):
        bay.send("guest", "locker " + selection, delay=.7)
        assert f"sidearm={expected} stowed=1" in state("guest", 1, 1)
    hold("host", "use")
    state("host", 1, 0)
    bay.send("guest", "locker fire down")
    hold("host", "check", motion="leaving")
    bay.send("guest", "locker fire up")
    state("host", 0, 0)
    line = state("guest", 0, 0)
    assert "sidearm=1 stowed=0" in line
    x, y = map(int, re.search(r"x=(-?\d+) y=(-?\d+)", line).groups())
    assert (x-2215)**2 + (y-1155)**2 >= 82**2, "exit occupied by host"
    hold("host", "use", motion="host-entering")
    state("guest", 1, 0)
    state("host", 1, 1)
    photo("host", "inside")
    for _ in range(6):
        bay.send("host", "locker orbit")
        state("host", 1, 1)
    photo("host", "orbit")
    views = [tuple(map(float, v)) for v in re.findall(r"LOCKER_VIEW .*?yaw=([-0-9.]+) pitch=([-0-9.]+)", (bay.folder/"host.log").read_text(errors="replace"))]
    assert len(views)>=7 and abs((views[-1][0]-views[-7][0]+180)%360-180)>10 and abs(views[-1][1]-views[-7][1])>2, views
    bay.send("host", "locker fire down")
    hold("host", "use", False, motion="host-leaving")
    bay.send("host", "locker fire up")
    state("guest", 0, 0)
    state("host", 0, 0, 1)
    hold("host", "check")
    state("guest", 0, 0)
    time.sleep(.65)
    photo("host", "empty")
    # Release during a voluntary client exit. No shot should be queued.
    bay.send("host", "locker place")
    time.sleep(1)
    hold("guest", "use")
    state("guest", 1, 1)
    bay.send("guest", "locker fire down")
    # The probe reads a single command file. Do not overwrite Use before the guest consumes it.
    guest_log = bay.folder / "guest.log"
    offset = guest_log.stat().st_size
    bay.send("guest", "locker use down", delay=0)
    with guest_log.open("rb") as stream:
        stream.seek(offset)
        for _ in range(500):
            if b"LOCKER_STEP enter=0 local=1" in stream.read():
                break
            time.sleep(.01)
        else:
            raise TimeoutError("guest voluntary exit did not start")
    bay.send("guest", "locker fire up", delay=.35)
    bay.send("guest", "locker use up")
    time.sleep(1.7)
    state("guest", 0, 0)
    server = (bay.folder / "host.log").read_text(errors="replace")
    entries = re.findall(r"LOCKER_HIDDEN local=(\d) age=([.\d]+)", server)
    print("authoritative entry durations", entries)
    assert [l for l,_ in entries]==["0","1","0"] and all(.449<=float(t)<.55 for _,t in entries)
    shots = re.findall(r"LOCKER_SHOT local=(\d) age=([.\d]+) ammo=(\d+)", server)
    for local in ("0", "1"):
        accepted = [float(t) for l,t,_ in shots if l==local]
        print("server accepted", local, accepted[:3])
        assert accepted and .449 <= accepted[0] < .75, (local, shots)
    assert "LOCKER_SHOT" not in server.rsplit("LOCKER_STEP enter=0 local=0", 1)[-1]
    for who in ("host", "guest"):
        log = (bay.folder / (who + ".log")).read_text(errors="replace")
        samples = re.findall(r"LOCKER_STEP enter=(\d) local=(\d) age=([-.0-9]+) x=([-.0-9]+) y=([-.0-9]+) speed=([-.0-9]+) hidden=(\d)", log)
        for entering in ("0", "1"):
            for local in ("0", "1"):
                frames = [(float(age),float(x),float(speed),int(hidden)) for e,l,age,x,y,speed,hidden in samples if e==entering and l==local]
                assert frames and max(x for _,x,_,_ in frames)-min(x for _,x,_,_ in frames)>105, (who, entering, local, frames)
                assert max(speed for _,_,speed,_ in frames)>100 and not any(h for *_,h in frames), frames
                print(who, "entry" if entering=="1" else "exit", "owner" if local=="1" else "observer", len(frames), "frames")
        grips = re.findall(r"LOCKER_GRIP enter=(\d) local=(\d) phase=([.\d]+)", log)
        errors = [float(e) for e in re.findall(r"LOCKER_PALM error=([.\d]+)", log)]
        print(who, "grip frames", len(grips), "max wrist target error (cm)", max(errors, default=None))
        assert errors and len(errors) >= len(grips) and max(errors) <= 1.2, (who, errors)
        unlocks = re.findall(r"LOCKER_UNLOCK held=(\d) age=([.\d]+) frame=(\d+)", log)
        triggers = re.findall(r"LOCKER_TRIGGER age=([.\d]+) frame=(\d+)", log)
        print(who, "unlocks", unlocks, "triggers", triggers)
        assert [h for h,_,_ in unlocks] == (["1"] if who=="host" else ["1","0"])
        assert len(triggers)==1 and 0 <= int(triggers[0][1])-int(unlocks[0][2]) <= 1
        for entering in ("1",):
            for local in ("0", "1"):
                phases = [float(t) for e,l,t in grips if (e,l)==(entering,local)]
                assert phases and max(phases)-min(phases) > .04, (who, entering, local, phases)
        contacts = re.findall(r"LOCKER_AUDIO opening=(\d) age=([-.0-9]+)", log)
        print(who, "contacts", contacts)
        assert [i for i,t in contacts] == ["1","0"]*7, (who,contacts)
        durations = [.315,.76,.315,.76,.76,.315,.76]
        assert all(float(t)<.20 for _,t in contacts[::2])
        assert all(abs(float(t)-expected)<.16 for (_,t),expected in zip(contacts[1::2],durations))
        angles = [float(a) for a in re.findall(r"LOCKER_DOOR time=[-.0-9]+ angle=([-.0-9]+)",log)]
        assert min(angles)<=-97 and abs(angles[-1])<1, (who,angles[-5:])
    print("PASS House D multiplayer: cancellation, occupancy, check, alternate exit, reuse, voluntary exit and empty check")
finally:
    for proc in bay.sessions.values():
        if proc.poll() is None:
            proc.terminate()
        proc.wait(30)
