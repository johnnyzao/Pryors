"""Validate the three reserved street anchors against the current V3 plan."""
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

FAMILY = Path(__file__).resolve().parents[1]/'Assets/Maps/PortoGaia/River/Laundry'
sys.path.insert(0, str(FAMILY))
import laundry
import city_lines


class Laundry(unittest.TestCase):
    def test_expansion(self):
        rows = list(city_lines.extra())
        lots = {r[0] for r in rows}
        self.assertEqual(len(rows),70)
        self.assertEqual(len(lots),len(rows))
        self.assertFalse(lots & (city_lines.EXCLUDED | set(laundry.SITES) | {89,273,88,90,260,262}))
        self.assertEqual({r[1] for r in rows},set(city_lines.WALL+city_lines.RAIL))
        all_rows = list(laundry.anchors())+rows
        models = json.loads((FAMILY/'Variants/kit.json').read_text())
        self.assertEqual(set(models),city_lines.NEW)
        for i,row in enumerate(all_rows):
            lot,model,_,kind,t,p = row
            self.assertEqual(kind=='Balcony',model in city_lines.RAIL)
            self.assertLess(math.dist(t[:3],p[:3]),.026)
            self.assertFalse(-510 < p[0] < -465 and 160 < abs(p[1]) < 425)
            for other in all_rows[:i]:
                self.assertGreater(math.dist(p[:2],other[-1][:2]),85 if model==other[1] else 23)

    def test_wall_contacts(self):
        rows = list(laundry.anchors())
        self.assertEqual([r[0] for r in rows], [270,271,279])
        models = json.loads((FAMILY/'Models/kit.json').read_text())
        self.assertEqual(set(models), {r[1] for r in rows})
        buildings = json.loads((FAMILY.parent/'layout.json').read_text(encoding='utf8'))['buildings']
        for lot,model,_,kind,opening,(x,y,z,angle) in rows:
            b = buildings[lot]
            a,end = b['p'][:2]
            length = math.dist(a,end)
            dx,dy = math.cos(math.radians(angle)),math.sin(math.radians(angle))
            self.assertAlmostEqual((x-a[0])*dy-(y-a[1])*dx,0,delta=.003)
            along = (x-a[0])*dx+(y-a[1])*dy
            points = [p for tri,uv in models[model] for p in tri]
            rail = kind == 'Balcony'
            self.assertEqual(rail, lot == 271)
            self.assertAlmostEqual(z,opening[2])
            self.assertGreater(min(p[2] for p in points)+z-b['base'],3)
            self.assertLess(max(p[1] for p in points),1.3)
            self.assertLess(max(abs(p[0]) for p in points),min(along,length-along))
            for sign in (-1,1):
                anchor = (sign*1.30, .87*.92 if rail else 0)
                self.assertLess(min(math.dist(p[:2],anchor) for p in points),.06)

    def test_later_replacement(self):
        with patch.dict(laundry.facades.RUNTIME_SITES, {271:'Replacement'}):
            self.assertEqual([row[0] for row in laundry.anchors()], [270,279])


if __name__ == '__main__':
    unittest.main()
