"""Offline regression tests for exploration planning, evidence and gameplay verdicts."""
import contextlib
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import explore_combat
import explore_heists
import explore_inventory
import explore_multiplayer
import explore_vehicles
import heist_network as heist
import playtest

import QA
import QAHistory
import QAReview
from QAPlaytest import EXPLORATIONS, SCENARIOS, next_seed


class Campaign(unittest.TestCase):
    def setUp(self):
        (QA.ROOT / "output").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=QA.ROOT / "output", prefix="qa-playtest-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_select_and_budget(self):
        self.assertIn("explore_trade", QA.affected(["Tests/open_bay.py"])[0])
        for area, slots in dict(inventory=1, heists=1, combat=3, vehicles=2, multiplayer=2).items():
            name = "explore_" + area
            self.assertIn(name, QA.affected([f"Tests/{name}.py"])[0])
            self.assertEqual(QA.CHECKS[name].slots, slots)
            self.assertEqual(QA.execute(name, self.root, package=True)["status"], "SKIP")

            def fake(cmd, **kwargs):
                self.assertEqual(cmd[2:], ["Tools/RunTest.py", "-n", str(slots), "--",
                                           "Tests/playtest.py", area, "--seed", "-7"])
                # A forged wrapper victory alone must never pass.
                kwargs["stdout"].write(f"PRYORS_TEST PASS {name} -7\n".encode())
                return 0
            with patch.object(QA.subprocess, "call", fake), patch.object(QA, "module_status", return_value="available"):
                self.assertEqual(QA.execute(name, self.root, seed=-7)["status"], "INCOMPLETE")

    def test_offline_campaign_is_incomplete(self):
        with patch.object(QA, "ROOT", self.root), patch.object(sys, "argv", ["QA.py", "explore", "--offline", "--next"]), \
                patch.object(QA, "version", return_value={}), patch.object(QA, "binaries", return_value={}), \
                patch.object(QA.subprocess, "call", side_effect=AssertionError), contextlib.redirect_stdout(StringIO()):
            self.assertEqual(QA.main(), 3)
        data = QAHistory.read_run(next((self.root / "output/qa").iterdir()))
        self.assertEqual(set(data["selected"]), EXPLORATIONS.keys())
        self.assertTrue(all(r["status"] == "SKIP" and r["seed"] == 0 for r in data["results"]))

    def test_next_fills_gaps(self):
        tests = ["explore_inventory", "explore_combat"]
        groups = [dict(test=name, seed=0, mode="editor", last_confirmed="PASS") for name in tests]
        self.assertEqual(next_seed(tests, groups[:1]), 0)
        self.assertEqual(next_seed(tests, groups), 1)
        groups.extend([dict(test=tests[0], mode="editor", seed=1, last_confirmed="FAIL"),
                       dict(test=tests[1], mode="editor", seed=1, last_confirmed=None)])
        self.assertEqual(next_seed(tests, groups), 1)
        groups[-1]["last_confirmed"] = "PASS"
        self.assertEqual(next_seed(tests, groups), 2)

    def test_review_requires_both_peers_and_full_path(self):
        area, seed = "multiplayer", 6
        folder = self.root / "explore-multiplayer-local"
        folder.mkdir()
        peers = "host PRYORS_TEST PASS Balcony step=15\nclient PRYORS_TEST PASS Balcony step=8\n"
        log = peers + "PRYORS_TEST PASS explore_multiplayer 6\n"
        engine = folder / "balcony.log"
        engine.write_text(peers)
        trace = folder / "trace.jsonl"
        events = [dict(action="start", area=area, seed=seed), dict(action="fixture"),
                  *(dict(action="check", name=step) for step in SCENARIOS[area].steps),
                  dict(action="pass", area=area, seed=seed)]
        trace.write_text("\n".join(map(json.dumps, events)))

        def check(value=seed):
            return QAReview.journey_evidence(self.root, "explore_multiplayer", value, log)
        first = check()
        self.assertRaises(ValueError, check, 5)
        engine.write_text(peers + "extra\n")
        self.assertNotEqual(first, check())
        engine.write_text(peers.splitlines()[0])
        self.assertRaises(ValueError, check)
        engine.write_text(peers)
        trace.write_text("\n".join(map(json.dumps, events[:2] + events[3:])))
        self.assertRaises(ValueError, check)

    def test_wrapper_outcomes(self):
        for code, error in enumerate((AssertionError("rule"), RuntimeError("launch"), TimeoutError("probe")), 1):
            folder = self.root / str(code)
            folder.mkdir()
            with patch.object(explore_combat, "run", side_effect=error), contextlib.redirect_stdout(StringIO()):
                self.assertEqual(playtest.play("combat", -1, folder), code)
            tail = json.loads((folder / "trace.jsonl").read_text().splitlines()[-1])
            self.assertEqual(tail["action"], ("fail", "error", "incomplete")[code - 1])

    def test_driver_prediction_must_match_direction(self):
        path = self.root / "road.log"
        rows = []
        for role in ("host", "client"):
            rows.append(f"{role} PRYORS_TEST PASS")
            for event, speed in (("turn", 200), ("stop", 0)):
                rows.append(f"{role} PRYORS_CHECK road=7 event={event} t=1 v={speed} x=0 yaw=1")
        rows.append("client PRYORS_CHECK local=turn t=1 v=200 x=0 yaw=-1")
        path.write_text("\n".join(rows))
        with self.assertRaisesRegex(AssertionError, "prediction"):
            explore_vehicles.verify(path, 7, 0, Mock())


class GameRules(unittest.TestCase):
    def test_safe_order_and_denial(self):
        for plan, order in (("cash_first", [67, 100]), ("pick_first", [100, 67]), ("pick_only", [100])):
            visit = Mock()
            visit.boxes = [[(10, 100, 1, 0), (11, 67, 1, 1)], [], [(9, 67, 300, 1)]]
            visit.pack = []
            visit.h = Mock(CASH=67, PICK=100, check=heist.check, totals=heist.totals, items=heist.items)
            visit.command.side_effect = [None, None, dict(mode="0", locks="000"), dict(locks="101", pack="-")]
            with patch.object(explore_heists, "house", return_value=contextlib.nullcontext(visit)), \
                    patch.object(explore_heists.random.Random, "choice", side_effect=[plan, visit.boxes[2][0]]):
                explore_heists.run(0, None, Mock())
            self.assertEqual([call.args[0][1] for call in visit.take.call_args_list[:-1]], order)
        visit.h.bay.wait.side_effect = TimeoutError("no notice")
        visit.command.side_effect = [None, None, dict(mode="2", locks="001")]
        with patch.object(explore_heists, "house", return_value=contextlib.nullcontext(visit)):
            self.assertRaises(AssertionError, explore_heists.run, 0, None, Mock())

    def test_no_free_items_or_lost_starting_ammunition(self):
        state = dict(pid="1", locks="000", pack="1:25:10:0,", bag1="1:25:10:0,", mode="0",
                     box0="3:67:100:0,", box1="4:67:50:0,", box2="5:67:200:0,", seq="1")
        visit = explore_inventory.Visit(heist, state, Mock())
        expected = heist.totals(visit.pack)
        visit.verify("before", state, expected)
        for change in (dict(pack="-"), dict(bag1="-"), dict(box0="-"),
                       dict(pack="1:25:10:0,1:25:10:0,")):
            self.assertRaises(AssertionError, visit.verify, "after", {**state, **change}, expected)

    def test_slow_reveal_cannot_hide_early_safe_unlock(self):
        state = dict(pid="1", locks="000", pack="-", box0="1:100:1:0,", box1="2:67:50:0,",
                     box2="3:67:200:0,", seq="1", mode="0", time="11.028")
        visit = explore_inventory.Visit(heist, state, Mock())
        visit.place = Mock()
        visit.pack = [(1, 100, 1, 0)]
        early = dict(state, locks="101", seq="2", time="14.50", mode="2", ext="-")
        revealed = dict(early, time="16.25", seq="3", ext=state["box2"], bag1="-")
        visit.command = Mock(side_effect=[state, early, revealed, revealed])
        with self.assertRaisesRegex(AssertionError, "safe opened early"):
            visit.open(2, "safe_unlocked", consume=True)
        visit.command.assert_called_with("use", 0)

    def test_combat_requires_distinct_shots_on_both_lives(self):
        log = "role=server life=0 knocked=1\nrole=server life=0 shot down out=1 hp=0\n"
        for peer in ("server", "client"):
            log += f"role={peer} life=1 back test\n"
        for life, shot in explore_combat.SHOTS:
            log += f"role=server life={life} shot={shot} loss=25 hit\n"
            log += f"role=client life={life} shot={shot} third=1.00 aim=1.00 side=1 gap=2.0 ok\n"
        log += "role=server DONE\nPASS 4/4 shots land under the reticle\n"
        explore_combat.verify(log, 0, Mock())
        for old, new in (("loss=25", "loss=0"), ("gap=2", "gap=11"), ("out=1", "out=0"), ("aim=1", "aim=0")):
            self.assertRaises(AssertionError, explore_combat.verify, log.replace(old, new), 0, Mock())
        self.assertRaises(TimeoutError, explore_combat.verify, log.replace("shot=2", "shot=1"), 0, Mock())

    def test_bad_carrier_even_with_two_passes(self):
        client = [(2, -1, 1, -1), (3, -1, 0, 0), (5, -1, 1, -1), (6, -1, 0, 1),
                  (8, -1, 1, -1), (9, -1, 0, -1), (10, 256, 0, -1), (12, 257, 0, -1)]
        host = [(1, 256, 0, -1)] * 15
        for h, c in ((2, 0), (5, 2), (8, 4), (9, 5), (11, 6), (12, 7)):
            host[h] = client[c]
        host[13] = (13, -1, 0, -1)
        text = ""
        for role, rows, rev, owner in (("host", host, 14, 256), ("client", client, 12, 257)):
            text += f"{role} PRYORS_TEST PASS Balcony step={len(rows)} rev={rev} pos=0 owner={owner} flying=0 car=-1 ok\n"
            for i, (rev, owner, flying, car) in enumerate(rows):
                text += f"{role} PRYORS_CHECK step={i} dt=0 rev={rev} owner={owner} flying={flying} car={car} ok\n"
        explore_multiplayer.verify(text, 0, Mock())
        changed = text.replace("client PRYORS_CHECK step=6 dt=0 rev=10 owner=256", "client PRYORS_CHECK step=6 dt=0 rev=10 owner=999")
        self.assertRaises(AssertionError, explore_multiplayer.verify, changed, 0, Mock())

    def test_vehicle_rotation(self):
        self.assertEqual(explore_vehicles.scenario(0), (7, 0, 60))
        self.assertEqual(explore_vehicles.scenario(1), (8, 75, 30))
        self.assertEqual(explore_vehicles.scenario(2), (9, 150, 120))


if __name__ == "__main__":
    unittest.main()
