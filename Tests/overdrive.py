"""Exercise the director without activating a real session."""
import datetime as dt
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("controller", ROOT / "Tools/Overdrive.py")
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)


class ControlTests(unittest.TestCase):
    def test_project_workflows(self):
        for path in ("AGENTS.md", "Docs/Rules/Studio.md", "Docs/Rules/Overdrive.md",
                     ".agents/skills/pryors-studio/SKILL.md",
                     ".agents/skills/pryors-overdrive/SKILL.md"):
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertEqual(controller.DATABASE, ROOT / "output/overdrive/sessions.sqlite")

    def test_isolation_and_expiry(self):
        (ROOT / "output").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "output") as folder:
            db = Path(folder) / "test.sqlite"
            run = controller.control
            self.assertFalse(run(db, "a", "OVERDRIVE STATUS", 1)["dispatch"])
            self.assertFalse(db.exists())
            self.assertEqual(run(db, "a", "overdrive studio 2h", 10)["deadline"], 7210)
            run(db, "b", "OVERDRIVE", 12)
            with self.assertRaises(ValueError):
                run(db, "a", "OVERDRIVE", 14)
            with self.assertRaises(ValueError):
                run(db, "a", "NORMAL", 16, True)
            self.assertFalse(run(db, "a", "OVERDRIVE STATUS", 7210, True)["dispatch"])
            self.assertFalse(run(db, "a", "NORMAL", 7211)["dispatch"])
            self.assertTrue(run(db, "b", "OVERDRIVE STATUS", 7211)["dispatch"])
            self.assertFalse(run(db, "b", "OVERDRIVE STOP", 7212)["dispatch"])

    def test_local_time(self):
        start = dt.datetime(2026, 12, 29, 21).timestamp()
        self.assertEqual(controller.parse("OVERDRIVE ATÉ 08:00", start), ("task", start + 39600))
        self.assertEqual(controller.parse("OVERDRIVE 30M", start), ("task", start + 1800))

    def test_no_accidental_activation(self):
        for value in ("example OVERDRIVE", "OVERDRIVE STOP NOW", "OVERDRIVE 0H",
                      "OVERDRIVE ATÉ 25:00", "OVERDRIVE STATUS 4H"):
            with self.assertRaises(ValueError):
                controller.parse(value, 0)


if __name__ == "__main__":
    unittest.main()
