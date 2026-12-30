"""Shared inspection poses and swept routes in actor XY, centimetres above the deck."""
from math import cos, sin, radians

X = 902.5
LIGHTS = [(X+u*662,v*662,248.) for u in (-1,0,1) for v in (-1,0,1) if u or v]


def paths():
    # Opposing shoulder lanes at both gates, then split around the fountain.
    for sign in (-1,1):
        inside = X+sign*48
        outer = X+sign*673
        yield 'Fountain'+str(sign), [(inside,-1170),(inside,-342),(X+sign*248,-221),
            (X+sign*248,221),(inside,342),(inside,1160)]
        yield 'Gallery'+str(sign), [(X,-1170),(X,-675),(outer,-675),
            (outer,675),(X,675),(X,1160)]
        yield 'Cross'+str(sign), [(outer,0),(X+sign*268,0)]
    yield 'Lookout',[(-1940,1160),(1940,1160)]
    yield 'Front',[(-1940,-1170),(1940,-1170)]
    yield 'Landing',[(-800,-1150),(X,-1150),(X,-710)]


def shots():
    # Standing fire between gates must hit the fountain. The screens protect
    # a crouch but leave the upper firing and shoulder planes clear.
    yield 'Axis',(X,-970,156),(X,970,156),True
    for angle in (30,150,210,330,45,135,225,315):
        def at(r,h):
            return X+r*cos(radians(angle)),r*sin(radians(angle)),h
        for z in (88,155):
            yield f'Bay{angle}-{z}',at(365,z),at(685,z),z==88 or angle%90==45
    for sign in (-1,1):
        yield 'Arch'+str(sign),(X,sign*1120,162),(X,sign*250,162),False
