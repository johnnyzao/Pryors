"""Local report history, regression selection and independent evidence checks."""
import contextlib
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import QA
import QAHistory
import QAReview


class Reports(unittest.TestCase):
    def setUp(self):
        (ROOT / "output").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="qa-history-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "output/qa"
        self.counter = 0

    def write(self, name, state, log="", **metadata):
        self.counter += 1
        folder = self.archive / f"20261227T1100{self.counter:02}Z-01234567"
        folder.mkdir(parents=True)
        row = dict(test=name, status=state, log=name + ".log", exit_code=int(state == "FAIL"))
        (folder / row["log"]).write_text(log)
        data = dict(status="INCOMPLETE" if state == "SKIP" else state,
                    selected={name: []}, results=[row], **metadata)
        QA.save(folder, data)
        return folder

    def cli(self, *args):
        out = StringIO()
        with patch.object(QA, "ROOT", self.root), patch.object(sys, "argv", ["QA.py", *args]), \
                contextlib.redirect_stdout(out):
            code = QA.main()
        return code, out.getvalue()

    def test_partial_runs_and_errors_do_not_clear_failures(self):
        self.write("duel", "PASS")
        self.write("duel", "FAIL")
        last = self.write("duel", "FAIL", "host PRYORS_TEST FAIL step=3")
        for state in ("ERROR", "SKIP", "INCOMPLETE"):
            self.write("duel", state)
        self.write("duel", "PASS", package_sha256="abc")
        summary = json.loads(self.cli("history", "--json")[1])
        editor, package = summary["tests"]
        self.assertEqual(editor["failure_streak"], 2)
        self.assertEqual(editor["last_issue"]["run"], last.name)
        self.assertIn("step=3", editor["last_issue"]["detail"])
        self.assertEqual(package["mode"], "package")
        self.assertNotIn("duel", self.cli("regress", "--package")[1])
        self.write("duel", "PASS")
        self.assertEqual(self.cli("regress", "--run")[0], 3)

    def test_bad_reports_and_untrusted_log_paths(self):
        folder = self.write("qa", "FAIL")
        data = QAHistory.read_run(folder)
        data["results"][0]["log"] = "../outside.log"
        QA.save(folder, data)
        (self.archive / "outside.log").write_text("FAIL: secret")
        bad = self.write("qa", "PASS")
        (bad / "result.json").write_text("{")
        duplicate = self.write("qa", "FAIL")
        data["results"] *= 2
        QA.save(duplicate, data)
        summary = json.loads(self.cli("history", "--json")[1])
        self.assertEqual(summary["invalid"], [bad.name, duplicate.name])
        self.assertEqual(summary["tests"][0]["last_issue"]["detail"], "Log unavailable")

    def test_regression_plan_uses_registry_only(self):
        self.write("qa", "FAIL", invocation=["untrusted"])
        self.write("skin", "FAIL")
        self.write("obsolete", "FAIL")
        with patch.object(QA, "execute_selected", return_value=[dict(test="qa", status="PASS")]) as run, \
                patch.object(QA, "version", return_value={}):
            self.cli("regress")
            run.assert_not_called()
            self.assertEqual(self.cli("regress", "--run")[0], 0)
            self.assertEqual(list(run.call_args.args[0]), ["qa"])

    def test_review_uses_log_evidence_and_scoped_inputs(self):
        source = self.root / "Source/Example.cpp"
        source.parent.mkdir()
        source.write_text("before")
        folder = self.write("qa", "PASS", "OK\n")
        data = QAHistory.read_run(folder)
        data["selected"]["qa"] = ["Source/Example.cpp"]
        data["inputs_sha256"] = QAReview.inputs(self.root, data["selected"], QA.CHECKS)
        log = folder / "qa.log"
        data["results"][0]["log_sha256"] = QAReview.digest(log)
        QA.save(folder, data)
        with patch.object(QA.subprocess, "call", side_effect=AssertionError):
            self.assertEqual(self.cli("review", folder.name)[0], 0)
            source.write_text("after")
            self.assertIn("Input changed", self.cli("review", folder.name)[1])
            source.write_text("before")
            log.write_text("OK\nextra line\n")
            self.assertEqual(self.cli("review", folder.name)[0], 3)
            log.unlink()
            self.assertIn("log unavailable", self.cli("review", folder.name)[1])
            self.assertEqual(self.cli("review", "../" + folder.name)[0], 3)

    def test_review_rejects_missing_peer_and_partial_run(self):
        folder = self.write("duel", "PASS", "host PRYORS_TEST PASS\n")
        data = QAHistory.read_run(folder)
        data["selected"]["qa"] = []
        data["inputs_sha256"] = QAReview.inputs(self.root, data["selected"], QA.CHECKS)
        data["results"][0]["log_sha256"] = QAReview.digest(folder / "duel.log")
        QA.save(folder, data)
        code, text = self.cli("review", folder.name, "--json")
        self.assertEqual(code, 3)
        issues = json.loads(text)["issues"]
        self.assertIn("Missing results", issues)
        self.assertIn("duel recorded PASS, observed INCOMPLETE", issues)
        self.assertTrue(any("Editor module" in issue for issue in issues))

    def test_exploration_queue_seed_and_outcomes(self):
        journey = self.root / "explore-trade-sample"
        journey.mkdir()
        trace = journey / "trace.jsonl"
        events = [dict(action="start", seed=42), dict(action="observed", refused=True),
                  dict(action="observed", refused=False), dict(action="pass", seed=42, pouch=0)]
        trace.write_text("\n".join(map(json.dumps, events)))
        (journey / "thief.log").write_text("Local engine evidence")

        def fake(cmd, **kwargs):
            self.assertEqual(cmd[2:], ["Tools/RunTest.py", "-n", "1", "--",
                                       "Tests/explore_trade.py", "--seed", "42"])
            kwargs["stdout"].write(b"PRYORS_TEST PASS explore_trade 42\r\n")
            return 0
        with patch.object(QA.subprocess, "call", fake), patch.object(QA, "module_status", return_value="available"):
            result = QA.execute("explore_trade", self.root, seed=42)
        self.assertEqual(result["seed"], 42)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["log_sha256"], QAReview.digest(self.root / "explore_trade.log"))
        check = QA.CHECKS["explore_trade"]
        for state in ("ERROR", "FAIL", "INCOMPLETE"):
            self.assertEqual(QA.classify(1, f"PRYORS_TEST {state} explore_trade", check), state)
        with self.assertRaises(ValueError):
            QAReview.trade_evidence(self.root, 42, "PRYORS_TEST PASS explore_trade 0")
        trace.write_text("\n".join(map(json.dumps, events[:-1])))
        with self.assertRaises(ValueError):
            QAReview.trade_evidence(self.root, 42, "PRYORS_TEST PASS explore_trade 42")

    def test_invalidation_cannot_close_a_regression(self):
        self.write("qa", "FAIL")
        self.write("qa", "PASS", error="Inputs changed during execution")
        self.assertIn("qa local", self.cli("regress")[1])
        folder = self.write("qa", "PASS")
        data = QAHistory.read_run(folder)
        data["status"] = "INCOMPLETE"
        data["selected"]["languages"] = []
        QA.save(folder, data)
        self.assertIn("qa local", self.cli("regress")[1])

    def test_numbered_module(self):
        folder = self.root / "Binaries/Win64"
        folder.mkdir(parents=True)
        dll = folder / "UnrealEditor-Pryors-1234.dll"
        dll.write_bytes(b"first")
        (folder / "UnrealEditor.modules").write_text(json.dumps({"Modules": {"Pryors": dll.name}}))
        first = QAReview.editor_module(self.root)
        self.assertEqual(first["name"], dll.name)
        dll.write_bytes(b"other")
        self.assertNotEqual(first, QAReview.editor_module(self.root))

    def test_mapping(self):
        for path in ("Tools/QA.py", "Tools/QAHistory.py", "Tools/QAReview.py", "Tools/Context.py"):
            self.assertIn("qa_history", QA.affected([path])[0])
        for path in ("PryorsTradeUse.cpp", "PryorsShops.cpp", "PryorsNotes.cpp", "PryorsTradeUI.cpp"):
            self.assertIn("explore_trade", QA.affected(["Source/Pryors/Gameplay/" + path])[0])

    def test_seed_variants_stay_separate(self):
        for seed, state in ((1, "FAIL"), (2, "PASS")):
            folder = self.write("explore_trade", state)
            data = QAHistory.read_run(folder)
            data["results"][0]["seed"] = seed
            QA.save(folder, data)
        self.assertIn("requires --seed 1", self.cli("regress")[1])
        self.assertIn("explore_trade editor", self.cli("regress", "--seed", "1")[1])

    def test_aimed_pass_does_not_clear_mixed_fire_failure(self):
        for state in ("FAIL", "PASS"):
            folder = self.write("explore_combat", state)
            data = QAHistory.read_run(folder)
            data["results"][0]["seed"] = 1
            if state == "PASS":
                data["results"][0]["protocol"] = "aimed"
            QA.save(folder, data)
        history = QAHistory.history(self.archive, QA.CHECKS)
        self.assertEqual([(g["mode"], g["failure_streak"]) for g in history["tests"]],
                         [("editor-mixed", 1), ("editor", 0)])
        self.assertIn("No matching regression", self.cli("regress", "--seed", "1")[1])
        for path in ("Tools/Invoke-PryorsEditor.ps1", "Tools/Confirm-PryorsEditor.ps1"):
            self.assertIn("guard", QA.affected([path])[0])


if __name__ == "__main__":
    unittest.main()
