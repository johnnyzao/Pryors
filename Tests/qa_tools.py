"""Regression tests for the agent tools. No game required."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import threading
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import QA
import Context
import Doctor


class AgentChecks(unittest.TestCase):
    def setUp(self):
        (ROOT / "output").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="qa-check-")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_selection(self):
        chosen, unknown = QA.affected(["Source/Pryors/Gameplay/Vehicles/PryorsCar.cpp",
                                       "Source/Pryors/UI/PryorsInventory.cpp"])
        self.assertFalse(unknown)
        self.assertTrue({"drift", "fleet", "network", "languages", "settings"} <= set(chosen))
        self.assertNotIn("vehicles", Context.areas("Assets/FilingCabinet/model.fbx"))
        for _, names in Context.AREAS.values():
            self.assertTrue(set(names.split()) <= QA.CHECKS.keys())
        chosen, unknown = QA.affected(["Source/new.cpp"])
        self.assertTrue(unknown)
        self.assertIn("network", chosen)

    def test_outcomes(self):
        solo, pair = QA.CHECKS["testzone"], QA.CHECKS["duel"]
        ok = "host PRYORS_TEST PASS"
        self.assertEqual(QA.classify(0, ok, pair), "INCOMPLETE")
        self.assertEqual(QA.classify(0, ok + "\nclient PRYORS_TEST PASS", pair), "PASS")
        self.assertEqual(QA.classify(0, ok + "\nPRYORS_TEST FAIL", solo), "FAIL")
        self.assertEqual(QA.classify(0, "PRYORS_TEST SKIP", solo), "SKIP")
        self.assertEqual(QA.classify(1, "Traceback (most recent call last)", solo), "ERROR")
        self.assertEqual(QA.execute("skin", self.folder)["status"], "INCOMPLETE")
        self.assertEqual(QA.execute("duel", self.folder, offline=True)["status"], "SKIP")

    def test_queue_and_report(self):
        def fake(cmd, **kwargs):
            self.assertEqual(cmd[2:7], ["Tools/RunTest.py", "-n", "2", "--", "Tests/Walkthrough.ps1"])
            kwargs["stdout"].write(b"PRYORS_TEST FAIL\n")
            return 1
        with patch.object(subprocess, "call", fake), patch.object(QA, "module_status", return_value="available"):
            row = QA.execute("duel", self.folder)
        QA.save(self.folder, row)
        self.assertEqual(json.loads((self.folder / "result.json").read_text())["status"], "FAIL")
        self.assertIn("FAIL", (self.folder / row["log"]).read_text())

    def test_light_checks_run_in_parallel_and_keep_order(self):
        barrier = threading.Barrier(3)
        calls = []

        def fake(name, *args):
            calls.append(name)
            if name in ("languages", "agent_rules", "run_archive"):
                barrier.wait(timeout=2)
            return {"test": name, "status": "FAIL" if name == "run_archive" else "PASS"}

        names = ["testzone", "run_archive", "agent_rules", "languages"]
        with patch.object(QA, "execute", side_effect=fake):
            results = QA.execute_selected(names, self.folder)
            first = next(results)
            self.assertEqual(first["test"], "run_archive")
            self.assertCountEqual(calls, ["languages", "agent_rules", "run_archive"])
            rows = [first, *results]
        self.assertEqual([row["test"] for row in rows], ["run_archive", "agent_rules", "languages", "testzone"])
        self.assertEqual([row["status"] for row in rows], ["FAIL", "PASS", "PASS", "PASS"])
        self.assertEqual(calls[-1], "testzone")

    def test_doctor_parallel_probes_keep_order_and_capture_errors(self):
        barrier = threading.Barrier(2)

        def version():
            barrier.wait(timeout=2)
            return {"branch": "main"}

        def sessions():
            barrier.wait(timeout=2)
            raise TimeoutError("session probe timed out")

        with patch.object(Doctor, "version", side_effect=version), \
             patch.object(Doctor, "sessions", side_effect=sessions), \
             patch.object(Doctor, "binaries", return_value={}), \
             patch.object(Doctor, "module_status", return_value="available"), \
             patch.object(Doctor, "bulk", return_value={}), \
             patch.object(Doctor, "queue", return_value=[]), \
             patch.object(Doctor, "latest", return_value={}):
            result = Doctor.diagnose()

        self.assertEqual(list(result), ["git", "engine", "binaries_utc", "editor_module",
                                        "bulk", "queue_tickets", "sessions", "last_qa"])
        self.assertEqual(result["git"], {"branch": "main"})
        self.assertEqual(result["sessions"], {"error": "session probe timed out"})

    def test_grip(self):
        # One point on the right hand, a tetrahedron at the origin and identity bone matrices.
        names = ["pelvis", *[f"spine_0{i}" for i in range(1, 6)], "neck_01", "head"]
        names += [bone + "_" + side for side in "lr" for bone in
                  ("thigh", "calf", "foot", "ball", "upperarm", "lowerarm", "hand", "middle_02")]
        topo = "".join(f"{n} 0 0 0 {i}\n" for i, n in enumerate(names))
        topo += f"v {names.index('hand_r')} 0 0 {names.index('hand_r')}\n"
        (self.folder / "skin_topology.txt").write_text(topo)
        prop = self.folder / "prop_SM_Test.txt"
        prop.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 0 1 2\nf 0 2 3\nf 0 3 1\nf 1 3 2\n")
        def verify(x, expected, *args):
            data = struct.pack("<16s4f32s10f", b"idle", 1, .5, -10, 1, b"SM_Test",
                               0, 0, 0, 0, 0, 0, 1, 1, 1, 1)
            data += struct.pack("<5f", 1, x, 0, 0, len(names))
            data += struct.pack("<12f", 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0) * len(names)
            (self.folder / "skin.bin").write_bytes(data)
            run = subprocess.run([sys.executable, "-B", ROOT / "Tests/skin.py", self.folder, *args],
                                 capture_output=True)
            self.assertEqual(run.returncode, expected, run.stderr + run.stdout)
            self.assertIn(b"PRYORS_TEST", run.stdout)
        verify(1.5, 0)
        verify(2.5, 1)
        verify(20, 1)
        verify(20, 0, "--release", "idle:0:1")
        prop.unlink()
        verify(1.5, 3)


if __name__ == "__main__":
    unittest.main()
