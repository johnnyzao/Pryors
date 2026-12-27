"""Synthetic regressions. Run directly with python -B."""
import unittest

from interaction_trace import audit


class TraceTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(t=i, base=[0, 0, z], goal=[0, 0, z], actual=[0, 0, z])
                     for i, z in enumerate([4, -4, 4])]
        self.data = dict(frames=self.rows, opening=[3, 2, 1, 0.5, 3],
                         limits=dict(path_cm=0, ik_cm=0, speed_cm_s=0, accel_cm_s2=0))

    def test_round_trip(self):
        self.assertTrue(all(m["first"] is None for m in audit(self.data).values()))

    def test_crossing_between_samples(self):
        self.rows[0]["actual"][0] = 8
        report = audit(self.data)
        self.assertEqual(report["rim_cm"]["first"], 1)
        self.assertEqual(report["rim_cm"]["peak"], 2.5)
        self.assertEqual(report["path_cm"]["first"], 0)

    def test_exit(self):
        self.rows[2]["actual"][1] = -8
        self.assertEqual(audit(self.data)["rim_cm"]["first"], 2)

    def test_missed_depth(self):
        self.rows[1]["actual"][2] = -2
        self.assertEqual(audit(self.data)["depth_shortfall_cm"]["peak"], 1)

    def test_irregular_clock(self):
        self.rows[2]["t"] = 3
        self.rows[1]["base"][0] = 2
        report = audit(self.data)
        self.assertEqual(report["ik_cm"]["peak"], 2)
        self.assertEqual(report["speed_cm_s"]["peak"], 2)
        self.assertEqual(report["accel_cm_s2"]["peak"], 2)

    def test_optional_channel(self):
        del self.data["opening"]
        for row in self.rows:
            row["wrist_deg"] = 12
        self.data["limits"]["wrist_deg"] = 10
        self.assertEqual(audit(self.data)["wrist_deg"]["first"], 0)

    def test_invalid(self):
        for value in (0, float("nan"), "1"):
            self.rows[1]["t"] = value
            with self.assertRaises(ValueError):
                audit(self.data)

    def test_missing_budget(self):
        del self.data["limits"]["path_cm"]
        with self.assertRaises(ValueError):
            audit(self.data)


if __name__ == "__main__":
    unittest.main()
