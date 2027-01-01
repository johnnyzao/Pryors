"""Check the Porto bridge against its original collision boxes without Unreal."""
import json
import sys
import unittest
from math import atan2, degrees, hypot, isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Tools.porto_bridge import assemble_bridge, pieces


def original_boxes():
    # Centre, dimensions in metres, yaw and pitch in degrees.
    # The quay junction owns the last 22 metres on each bank.
    for length, width, level in ((256, 20, 4), (700, 28, 45)):
        yield 0, 0, level - .5, length, width, 1, 90, 0
        for side in (-1, 1):
            yield side * width * .45, 0, level, length, width * .1, .18, 90, 0
            yield side * (width / 2 - .16), 0, level + .59, length, .32, 1.18, 90, 0

    for bank in (-1,1):
        for side in (-1,1):
            far = (133.58 if bank>0 else 132.6) if side>0 else (129.58 if bank>0 else 128.6)
            path = [(9.84,128),(12,128.4 if side<0 else 130),(22,far)]
            for x,y in path:
                yield side*x,bank*y,4.62,.48,.48,1.34,0,0
            for (x,y),(u,v) in zip(path,path[1:]):
                yield side*(x+u)/2,bank*(y+v)/2,4.59,hypot(u-x,v-y),.32,1.18,degrees(atan2(bank*(v-y),side*(u-x))),0

    for x in (-11.1, 11.1):
        for y in range(-120, 120, 6):
            start = 40.8 - 37.3 * (y / 120) ** 2
            end = 40.8 - 37.3 * ((y + 6) / 120) ** 2
            for a, b, size in ((start, end, .8), (start - 3.3, end - 3.3, .8),
                               (start, end - 3.3, .32), (start - 3.3, end, .32)):
                pitch = degrees(atan2(b - a, 6))
                yield x, y + 3, (a + b) / 2, hypot(6, b - a), size, size, 90, pitch
            if y % 12 == 0:
                yield x, y, (44 + start) / 2, 44 - start, .6, .6, 0, 90
        for y in (-300, -240, -180, -120, 120, 180, 240, 300):
            yield x, y, 20.5, 47, 2, 2, 0, 90


class PortoBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        layout = ROOT / "Assets/Maps/PortoGaia/River/layout.json"
        cls.plan = json.loads(layout.read_text(encoding="utf-8"))
        cls.bridge = list(pieces(cls.plan))

    def test_collision(self):
        def rounded(box):
            return tuple(round(value, 6) for value in box)

        solids = [rounded(row[1:-1]) for row in self.bridge if row[-1]]
        self.assertCountEqual(solids, map(rounded, original_boxes()))

    def test_scope(self):
        decks = [r for r in self.plan["roads"] if r["kind"] in ("lower", "upper")]
        self.assertEqual(len(decks), 2)
        self.assertCountEqual(self.bridge, pieces({"roads": decks, "access": []}))

    def test_finishes(self):
        self.assertEqual({row[0] for row in self.bridge}, {"Road", "Walk", "Granite", "Iron", "White"})
        for finish, x, y, z, w, d, h, yaw, pitch, solid in self.bridge:
            self.assertTrue(all(map(isfinite, (x, y, z, w, d, h, yaw, pitch))))
            self.assertGreater(min(w, d, h), 0)
            if finish == "White":
                self.assertFalse(solid)

    def test_instance_groups(self):
        instances = []

        def group(label, mesh, material, transforms, *, solid_block, **options):
            self.assertEqual(mesh, "/Engine/BasicShapes/Cube")
            for transform in transforms:
                instances.append((material, *transform, solid_block))

        api = {"load": str, "transform": lambda *coords: coords, "group": group}
        assemble_bridge(api, self.plan)
        path = "/Game/Pryors/Environments/PortoBridge/M_Bridge_"
        self.assertCountEqual(instances, ((path + finish, *rest) for finish, *rest in self.bridge))

    def test_deck_details(self):
        details = [row for row in self.bridge if not row[-1]]
        for z, half_length, edge in ((4, 128, 8), (45, 350, 11.2)):
            deck = [row for row in details if abs(row[3]-z) < .1]
            kerbs = [row for row in deck if row[0] == "Granite"]
            lines = [row for row in deck if row[0] == "White"]
            self.assertEqual(len(kerbs), 2)
            self.assertEqual(sum(abs(row[1]) > .01 for row in lines), 2)
            self.assertTrue(any(abs(row[1]) < .01 for row in lines))
            for finish, x, y, level, length, width, height, yaw, pitch, solid in deck:
                self.assertLessEqual(abs(y)+length/2, half_length)
                self.assertAlmostEqual(yaw, 90)
                if finish == "White":
                    self.assertLess(abs(x)+width/2, edge)
                    self.assertLess(z, level+height/2)
                    self.assertLess(level+height/2, z+.01)
                else:
                    self.assertAlmostEqual(abs(x)-width/2, edge, delta=.01)
                    self.assertAlmostEqual(level+height/2, z+.09, delta=.01)


if __name__ == "__main__":
    unittest.main()
