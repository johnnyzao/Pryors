import json
box = lambda c, s: dict(centre_cm=c, size_cm=s)
json.dump({'id': 'PlotWall', 'title': 'Muro aberto', 'family': 'PlotWallProps', 'sheet': '.', 'atlas': [1024, 2048], 'size_cm': [602, 70, 300], 'mount': 'floor', 'budget': 700,
 'content': 'Neighbourhood', 'tile': 'x', 'moves': {},
 'meshes': {
  '_Base': {'parts': ['Base'], 'collision': [box([0, 0, 60], [34, 532, 120])]},
  '_Bars': {'parts': ['Bars'], 'collision': []},
  '_Post': {'parts': ['Post'], 'collision': [box([0, 0, 207.5], [8, 8, 175])]},
  '_Pillar': {'parts': ['Pillar'], 'pivot_cm': [0, 266, 0], 'collision': [box([0, 0, 150], [44, 60, 300])]},
  '_Corner': {'parts': ['Corner'], 'pivot_cm': [0, -266, 0], 'collision': [box([0, 0, 150], [60, 60, 300])]}},
 'lod_screen': [1, .3, .12]}, open('prop.json', 'w'), indent=1)
