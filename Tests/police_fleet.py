"""Verify the installed police fleet files without opening an Unreal session."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'Tools/Atelier/CarBody'))
from fvc import read
from police_fleet import CARS, FLEET


def check_profile(slug, parts):
    """Check the roof end, fixed glazing, floor and disc face orientation."""
    drawn = (ROOT/'Tools/Atelier/CarBody/cars'/slug/'look.py').exists()  # rebuilt with the light method
    def coords(part, slot):
        pivot, sections = parts[part]
        return dict(sections)[slot][:, :3] + pivot

    windows = np.vstack([v[:, :3] + pivot for pivot, sections in parts.values()
                         for key, v in sections if key == 'window'])
    for side in (-1, 1):
        for part in ('Front', 'Rear'):
            pane = coords(f'{part}{side}', 'window')
            assert np.all(pane[:, 1] * side > 30), (slug, part, 'wrong side')
            assert np.ptp(pane[:, 0]) > 45 and np.ptp(pane[:, 2]) > 20, (slug, part, 'pane')
        # Measure the pillar on a horizontal slice through the transparent
        # panels. Wide opaque strips and windows crossing a door shut line
        # both survive a conventional hole scan.
        def interval(part, height):
            pane = coords(part, 'window').reshape(-1, 3, 3)
            q = np.roll(pane, -1, axis=1)
            use = (pane[:, :, 2] < height) != (q[:, :, 2] < height)
            aa, bb = pane[use], q[use]
            xx = aa[:, 0] + (bb[:, 0]-aa[:, 0])*(height-aa[:, 2])/(bb[:, 2]-aa[:, 2])
            return xx.min(), xx.max()
        for h in (108., 116., 123.):
            a, _ = interval(f'Front{side}', h)
            b, c = interval(f'Rear{side}', h)
            assert 9 < a-c < 22, (slug, 'centre pillar', h, a-c)
            if slug == 'stahl':
                edge = np.interp(h*149.1/146, [104,135], [-119,-94])
                assert b-edge > (1 if slug=='stahl' else 2), (slug,'rear glass enters fixed pillar', h,b,edge)
    if slug == 'adler' and not drawn:  # a swatch of the shared texture
        # The lower surround crosses x = -190 cm. Both halves must use the
        # dark trim swatch all the way to the centre, including narrow faces.
        panel = dict(parts['Body'][1])['paint'].reshape(-1, 3, 8).mean(1)
        x, y, z = panel[:, :3].T
        surround = (x > -191) & (x < -189) & (abs(y) < 16) & (z > 107) & (z < 108) & (panel[:, 5] > .8)
        assert np.any(surround & (x < -190)), 'missing lower rear window surround'
        assert np.allclose(panel[surround, 6:], [1642/2048, 750/2048], atol=.0005), 'body paint on lower rear window surround'
    if slug == 'stahl':
        rear = windows[(windows[:, 0] < -130) & (np.abs(windows[:, 1]) > 51)]
        assert len(rear) and rear[:, 2].max() > 119, 'missing estate quarter glass'
        assert parts['Boot'][0][2] > 126, 'estate hinge below roof'
        # The top and rear projections meet across the middle of the tailgate.
        # Trace through both, as a painted band passes a simple hole detector.
        glass = coords('Boot', 'window').reshape(-1, 3, 3)
        a, b, c = glass[:, :, 1:].transpose(1, 0, 2)
        def cross(p, q):
            return p[:, 0]*q[:, 1] - p[:, 1]*q[:, 0]
        area = cross(b-a, c-a)
        for y in (-34., -17., 0., 17., 34.):
            for z in np.arange(107., 121.5, .5):  # the pane ends there, under the spoiler
                p = (y, z) - a
                s = cross(p, c-a)
                t = cross(b-a, p)
                inside = (np.abs(area) > 1e-5) & (s*area >= -1e-5) & (t*area >= -1e-5)
                assert np.any(inside & ((area-s-t)*area >= -1e-5)), ('broken rear pane', y, z)
    if slug in ('karsen','adler'):
        # The dark floor must not reach the exterior below the two doors.
        shell = dict(parts['Body'][1])['paint']
        if (slug == 'karsen') or drawn:  # it has a drawn atlas of its own: the floor is what faces up or down at that height
            t = shell[:, :3].reshape(-1, 3, 3)
            n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
            floor = np.repeat(abs(n[:, 2]) > .95*np.linalg.norm(n, axis=1), 3)
        else:
            floor = np.isclose(shell[:, 7], 750/2048, atol=.0005)
        zone = (abs(shell[:, 0]) < 88) & np.isclose(shell[:, 2], 23.4 if slug=='karsen' else 21.5 if drawn else 20.34, atol=.03)
        assert np.any(zone & floor), (slug,'missing floor')
        assert np.all(abs(shell[zone & floor, 1]) < 81), (slug,'floor outside sill')

    for name, (pivot, sections) in parts.items():
        if not name.startswith('Roda_'):
            continue
        disc = dict(sections)['paint'].reshape(-1, 3, 8)
        if slug == 'karsen' or drawn:  # drawn spokes have sides and backs: only the flat faces at the front must look outwards
            side = np.sign(pivot[1])
            t = disc[:, :, :3].astype(float)
            n = np.cross(t[:, 2]-t[:, 0], t[:, 1]-t[:, 0])[:, 1] * side
            area = np.linalg.norm(np.cross(t[:, 2]-t[:, 0], t[:, 1]-t[:, 0]), axis=1)
            depth = t[:, :, 1].mean(1) * side
            front = (abs(n) > .8*area) & (area > .02) & (depth > depth.max()-4)
            assert front.sum() > 20 and np.all(n[front] > 0), (slug, name, 'spokes turned inwards', front.sum(), (n[front] <= 0).sum())
        else:
            assert np.all(np.mean(disc[:, :, 4], axis=1) * np.sign(pivot[1]) >= -1e-4), (slug, name, 'inverted disc')
        radius = np.hypot(disc[:, :, 0], disc[:, :, 2]).max()
        assert radius > pivot[2] * .64, (slug, name, 'missing rim')


def verify(slug, folder):
    _, _, length, width, height, front, rear, radius, track, _ = CARS[slug]
    reference = {}
    for lod in ('','LOD1','LOD2','LOD3'):
        for bay in ('','Bay'):
            parts = read(folder/(slug+bay+lod+'.fvc'))
            if not lod:
                reference[bay] = parts
            assert list(parts)==list(reference[bay]), (slug,lod,bay)
            assert len(parts)==(5 if bay else 11)
            for name,(pivot,sections) in parts.items():
                np.testing.assert_allclose(pivot,reference[bay][name][0],atol=.001)
                assert sections and all(len(v)>0 and len(v)%3==0 and np.isfinite(v).all() for _,v in sections)
                if name.startswith('Roda_'):
                    np.testing.assert_allclose(pivot,[front if name[5]=='D' else rear,
                                                       track/2 if name.endswith('D') else -track/2,radius],atol=.001)
            if bay:
                continue
            assert list(parts)==['Body','Roda_DE','Roda_DD','Roda_TE','Roda_TD','Hood',
                                 'Front-1','Front1','Rear-1','Rear1','Boot']
            assert ('window' in dict(parts['Boot'][1])) == (slug!='adler')
            assert all('window' in dict(parts[n][1]) for n in list(parts)[6:10])
            assert 'Bay272A30' in dict(parts['Body'][1])
            if not lod:
                check_profile(slug, parts)
            xyz = np.vstack([v[:,:3]+pv for pv,ss in parts.values() for _,v in ss])
            assert abs(np.ptp(xyz[:,0])-length)<9 and abs(xyz[:,2].max()-height)<8
            assert width-6 < np.ptp(xyz[:,1]) < width+34
    print('PASS',slug,'four levels, pivots, wheels, steering and glass')


if __name__ == '__main__':
    for car in CARS:
        verify(car, Path(sys.argv[1])/f'{car}-body/carfleet' if len(sys.argv)>1 else FLEET)
