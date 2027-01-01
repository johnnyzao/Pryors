"""Check the packed geometry without Unreal. Desktop Python with NumPy and Pillow."""
from pathlib import Path
import json
import math
import sys
import numpy as np
from PIL import Image
import coast_rim as coast
HERE = Path(__file__).resolve().parent


def cross(t):
    return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])


class Surface:
    def __init__(self,t):
        self.tri = t
        self.low = t[:,:,:2].min(axis=1)-1e-5
        self.high = t[:,:,:2].max(axis=1)+1e-5

    def trace(self,points):
        low,high = points.min(axis=0),points.max(axis=0)
        t = self.tri[((self.high>=low)&(self.low<=high)).all(axis=1)]
        coords = np.concatenate((t[:,:,:2],np.ones((*t.shape[:2],1))),axis=2)
        valid = np.abs(np.linalg.det(coords))>1.e-10
        t = t[valid]
        inv = np.linalg.inv(coords[valid])
        low,high = t[:,:,:2].min(axis=1)-1e-5,t[:,:,:2].max(axis=1)+1e-5
        out = np.empty(len(points))
        for i,p in enumerate(points):
            near = np.flatnonzero(((high>=p)&(low<=p)).all(axis=1))
            coeff = np.array([*p,1.]) @ inv[near]
            keep = coeff.min(axis=1)>-1e-7
            out[i] = np.max((coeff[keep]*t[near[keep],:,2]).sum(axis=1),initial=-np.inf)
        return out


def check():
    info,data = coast.read()
    points = np.frombuffer(data,'<f4').reshape(-1,3,3).astype(float)/100
    assert np.isfinite(points).all()
    assert len(points)<info['old_ground']
    assert len(info['plants'])==len(info['old_plants'])==146
    land = points[:-info['batches'][3]]
    assert len(land)>0
    ground = Surface(land)
    angle = np.array([math.cos(450/700),-math.sin(450/700)])
    radii = np.arange(783,852)
    z = ground.trace(radii[:,None]*angle)
    ramp = 2.2+np.minimum(0,radii-806)*.89/22
    assert np.all(np.abs(z[:3]-ramp[:3])<.5) and np.all(z[3:]<ramp[3:]+.13)
    # The first four directions cross the high rim. Two more are the
    # centre lines built into the sand material. Trace the full descent.
    rays = [(-170,-750,3.2,15.),(220,780,3.2,15.),(-540,-440,2.1,13.),(535,500,2.,13.),
            (math.cos(657/700),-math.sin(657/700),3.4,12.),
            (math.cos(470/700),-math.sin(470/700),20.,30.)]
    survey = json.loads((coast.ROOT/'Assets/Maps/PortoGaia/River/layout.json').read_bytes())
    for i,(dx,dy,limit,peak) in enumerate(rays):
        unit = np.array([dx,dy])/math.hypot(dx,dy)
        crest = np.array(survey['coast'][int(dy>0)])[:,[0,2]]
        other = np.roll(crest,-1,axis=0)
        offset = crest@[-unit[1],unit[0]]
        keep = (offset*np.roll(offset,-1)<=0)
        p = offset[keep]
        q = np.roll(offset,-1)[keep]
        intercept = crest[keep]+(other[keep]-crest[keep])*(p/(p-q))[:,None]
        station = np.ceil((intercept@unit).max()*2)/2
        path = (station+np.arange(0,420,.5))[:,None]*unit
        heights = ground.trace(path)
        first = math.degrees(math.atan2(heights[0]-heights[40],20))
        wet = np.flatnonzero(heights<=-.05)[0]
        assert wet>120 and np.isfinite(heights[:wet+1]).all()
        worst = math.degrees(math.atan(np.max(np.abs(np.diff(heights[:wet])))*2))
        assert first<limit and worst<peak,(i,first,worst)
        print(f'Axis {i+1} first 20 m {first:.2f} degrees peak {worst:.2f} degrees')
    banks = json.loads((HERE/'banks.json').read_bytes())
    chart = json.loads((HERE/'paper_ii.json').read_bytes())
    assert len(banks)==len(chart)==2
    for ring,plate in zip(banks,chart):
        assert len(ring)==len(plate)>500 and ring[0]==ring[-1]
        for (x,y),(u,v) in zip(ring,plate):
            assert math.dist((1020+y,782-x),(u,v))<.0001 and 0<u<2040 and 0<v<1564
    atlas = np.asarray(Image.open(HERE/'T_ShoreRim.png'))
    shared = np.asarray(Image.open(coast.ROOT/'Assets/Maps/PortoGaia/River/T_Shore.png'))
    assert atlas.shape==(4096,4096,3)
    assert np.array_equal(atlas[:,:,1],shared[:,:,1])
    assert np.all(atlas[:,:,2]>=atlas[:,:,0])  # Extra foam at outer shelves.
    sample = np.array(json.loads((HERE/'shorelines.json').read_bytes()))
    pixels = np.rint(sample.reshape(-1,2)*2+2047.5).astype(int)
    assert atlas[pixels[:,1],pixels[:,0],2].min()>=220
    assert atlas[2048,2048,2]==0
    print('PASS',info['path'],len(points),'triangles and',sum(map(len,banks)),'shore points')


if __name__=='__main__':
    check()
