"""Offline contract checks for furniture capture drivers."""
from pathlib import Path
import tempfile
import unittest

from furniture_capture import capture_shot

ROOT = Path(__file__).resolve().parents[1]


class CaptureRules(unittest.TestCase):
    def invoke(self, *, produce=True, stale=False, empty=False):
        output = ROOT / "output"
        output.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output, prefix="capture-contract-") as temporary:
            folder = Path(temporary)
            command = folder / "zone.cmd.png"
            destination = folder / "open.png"
            if stale:
                command.write_bytes(b"old")
            calls = []
            clock = [0.0]

            def send(who, text):
                calls.append((who, text))
                # The engine leaves an existing command screenshot untouched.
                if produce and not command.exists():
                    command.write_bytes(b"" if empty else b"fresh")

            def sleep(seconds):
                clock[0] += seconds

            try:
                capture_shot(folder, "zone", send, "open", sleep=sleep, monotonic=lambda: clock[0])
                outcome = "returned"
            except TimeoutError as error:
                outcome = ("timeout", str(error))
            data = destination.read_bytes() if destination.exists() else None
            return outcome, calls, data, command.exists(), clock[0]

    def test_removes_stale_screenshot_and_moves_fresh_output(self):
        outcome, calls, data, pending, duration = self.invoke(stale=True)
        self.assertEqual(b"fresh", data)
        self.assertEqual("returned", outcome)
        self.assertEqual([("zone", "shot open")], calls)
        self.assertFalse(pending)
        self.assertAlmostEqual(duration, .3)

    def test_missing_screenshot_times_out_with_name(self):
        outcome, calls, data, _, duration = self.invoke(produce=False)
        self.assertEqual(("timeout", "open"), outcome)
        self.assertEqual([("zone", "shot open")], calls)
        self.assertIsNone(data)
        self.assertAlmostEqual(duration, 20, delta=.21)

    def test_empty_frame_never_counts_as_success(self):
        outcome, _, data, _, _ = self.invoke(empty=True)
        self.assertEqual(("timeout", "open"), outcome)
        self.assertIsNone(data)

    def test_stale_frame_without_replacement_times_out(self):
        outcome, _, data, pending, _ = self.invoke(stale=True, produce=False)
        self.assertEqual(("timeout", "open"), outcome)
        self.assertFalse(pending)
        self.assertIsNone(data)

    def test_all_three_callers_keep_existing_capture_names(self):
        expected = {
            "drawer_chest.py": ['f"{state}-{spot}"'],
            "furniture_photo.py": ['f"{state}-{yaw:03}"'],
            "testzone_furniture.py": ["entrance", "cash-table", "near", "first-drawer", "halfway",
                                      "open", "open-closed-panel", "away"],
        }
        for filename, names in expected.items():
            text = (ROOT / "Tests" / filename).read_text(encoding="utf-8-sig")
            for name in names:
                self.assertIn(name, text, (filename, name))


if __name__ == "__main__":
    unittest.main()
