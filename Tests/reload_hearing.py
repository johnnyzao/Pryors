"""Run with python Tools/RunTest.py -n 2 -- Tests/reload_hearing.py [--shots]. --shots skips the reloads."""
import re
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import teams
from field_inventory import Probe, engine_editor
from landing_steps import launch, position
from test_weapon_bank import weapon_bank

LEVELS = [levels for takes, levels in weapon_bank().values()]


def events(player, offset):
    with player.log.open("rb") as stream:
        stream.seek(offset)
        return re.findall(rb"PRYORS_RELOAD_AUDIO event=(\w+) local=(\d+) design=(\d+) gain=([\d.]+)", stream.read())


def check_magazine(player, offset, local, design):
    with player.log.open("rb") as stream:
        stream.seek(offset)
        data = stream.read().decode("utf8", errors="replace")
    matches = re.findall(rf"RELOAD_WAVE name=(\w+) local={int(local)} time=([.0-9]+) until=([.0-9]+) offset=([.0-9-]+)", data)
    assert len(matches) == 1, matches
    wave, clock, until, seek = matches[0]
    expected = {0:"MK4A", 3:"AWX", 4:"KA47", 1:"PX9S", 5:"MX7", 9:"R38", 10:"T45", 11:"LB6", 12:"G200"}[design]
    assert re.fullmatch(f"Weapon_{expected}_Reload_\\d", wave), wave
    error = float(clock) - float(until) + {0: 2.3, 1: 2.2, 3: 2.8, 4: 2.4, 5: 2.6, 9: 2.5, 10: 2.4, 11: 2.4, 12: 5.}[design] - float(seek)
    print(player.name, wave, "playback clock error ms", round(error * 1000, 1), flush=True)
    assert abs(error) < .05, matches


def shots(player, offset, design):
    name = {9:"R38", 10:"T45", 11:"LB6", 12:"G200"}[design]
    with player.log.open("rb") as stream:
        stream.seek(offset)
        data = stream.read().decode("utf8", errors="replace")
    return [(int(s), float(g)) for s, g in re.findall(rf"SOUND_TRACE cue=\S*/Weapon_{name}_Shot_\d\.\S+ spatial=(\d) gain=([.\d]+)", data)]


def check_shot(host, viewer, probe, cm, design):
    """The owner hears a trial at its calibrated level and the other player at .7 * (1 - d / 150 m)^2, to nothing at 150 m."""
    position(host, viewer, cm)
    probe.run(f"reloadModel {design}")
    time.sleep(1.2)
    local, remote = host.log.stat().st_size, viewer.log.stat().st_size
    ammo = probe.run("state")["ammo"]
    probe.tap("LeftMouseButton")
    fired = ammo - probe.until(lambda s: s["ammo"] < ammo, "shot")["ammo"]
    time.sleep(1)
    a, b = shots(host, local, design), shots(viewer, remote, design)
    level = LEVELS[design]
    print("shot", design, cm, fired, a, b, flush=True)
    assert len(a) == fired and all(s == 0 and abs(g - level["Shot"]) < .001 for s, g in a), a
    assert len(b) == fired and all(s == 1 and abs(g - .7 * level["ShotWorld"] * (1 - cm / 15000) ** 2) < .02 for s, g in b), b


def check(host, viewer, probe, cm, cancel=False, design=0):
    position(host, viewer, cm)
    probe.run(f"reloadModel {design}")
    time.sleep(1.2)
    ammo = probe.run("state")["ammo"]
    probe.tap("LeftMouseButton")
    probe.until(lambda s: s["ammo"] < ammo, "fire before reload")
    time.sleep(1.6 if design == 3 else .45)  # Let the separate AWX shot bolt finish.
    local, remote = host.log.stat().st_size, viewer.log.stat().st_size
    state = probe.tap("R")
    assert state["reloading"], state
    if cm < 2000:
        teams.wait("remote start", lambda: events(viewer, remote), 4)
        time.sleep(.2)
        active = events(viewer, remote)
        assert [e[0] for e in active] == [b"start"], active
    if cancel:
        assert probe.run("state")["reloading"]
        assert not probe.tap("Two")["reloading"]
    else:
        probe.until(lambda s: not s["reloading"] and s["ammo"] == ammo, "reload completion", 6)
    time.sleep(.7)
    a, b = events(host, local), events(viewer, remote)
    print(cm, cancel, a, b, flush=True)
    assert viewer.check(humans=2)
    owner_gain = LEVELS[design]["Reload"]
    assert [e[3] for e in a if e[:2] == (b"start", b"1")] == [f"{owner_gain:.6f}".encode()]
    check_magazine(host, local, True, design)
    if cm >= 2000:
        assert not b
    else:
        check_magazine(viewer, remote, False, design)
        # A normal server completion can arrive before the listener's clock reaches the deadline.
        assert [e[0] for e in b] in ([b"start"], [b"start", b"stop"])
        if cancel:
            assert b[-1][0] == b"stop"
        assert b[0][1:3] == (b"0", a[0][2])
        assert abs(float(b[0][3]) - .75 * LEVELS[design]["ReloadWorld"] * (1 - cm / 2000)) < .001


def run(folder, port):
    players = []

    def peer(name, url, flags):
        player = teams.Player(engine_editor(), folder, name, url, True, flags + " -PryorsReloadAudioProbe -PryorsSoundTrace -FORCELOGFLUSH")
        players.append(player)
        teams.wait(name, lambda: player.read() and int(player.last["ms"]) > 500, 120)
        return player

    try:
        host = peer("host", teams.MAP + "?listen?MaxPlayers=3?PryorsName=Host",
                    f"-port={port} -MULTIHOME=127.0.0.1 -ModelContextProtocolPort={port+1} "
                    "-PryorsFieldTest -ChatTest -VoiceTest")
        viewer = peer("viewer", f"127.0.0.1:{port}?Profile=0?PryorsName=Ines",
                      f"-ModelContextProtocolPort={port+2}")
        teams.wait("connected", lambda: viewer.check(humans=2), 40)
        time.sleep(2)
        probe = Probe(host.proc, folder)
        probe.command_file, probe.log_file = host.path, host.log
        if "--shots" not in sys.argv:
            # The R-38 goes before the PX9-S: the last pistol stays in the second slot, and a trial cannot be drawn from it here.
            for design in (3, 4, 9, 1, 5, 10, 11, 12):
                check(host, viewer, probe, 200, design=design)
            for cm in (200, 1990, 2000, 2010):
                check(host, viewer, probe, cm)
            check(host, viewer, probe, 200, True)
        for design in (9, 10, 11, 12):
            for cm in (200, 5000):
                check_shot(host, viewer, probe, cm, design)
        print("PASS shot distance" if "--shots" in sys.argv else "PASS reload and shot distance, owner playback and interruption")
    finally:
        for player in reversed(players):
            try:
                player.leave()
            except Exception:
                player.stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=teams.OUTPUT, prefix="reload-") as tmp:
        with patch.object(teams, "launch_game", lambda cmd, **kw: launch(cmd, fps=35, **kw)):
            run(Path(tmp), 21871)
