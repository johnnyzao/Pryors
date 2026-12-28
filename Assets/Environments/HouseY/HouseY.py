"""House Y. TestZone distances are in centimetres, with the entrance facing -Y."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKAGE = "/Game/Pryors/Environments/HouseY/Estate"
MESHES = ("Quinta", "Gallery", "Residence", "Court")
ORIGIN_X = 5000
ORIGIN_Y = 13200
# Interactive pieces have a separate life cycle from the shell and the fixed furniture.
# Model, X, Y, standing surface, forward yaw.
CACHE = (
    (5, -962, -88, 4, 0), (0, 952, -84, 4, 180), (0, -951, 447, 4, 0),
    (5, 960, 467, 4, 180),
    # Salon and billiards
    (5, -1940, -900, 4, 0), (0, -1052, -890, 4, 180),
    (0, -1937, -134, 4, 0), (3, -1200, 53, 4, 90), (5, -1941, 380, 4, 0),
    # Workshop and kitchen
    (14, 1082, -795, 4, 0), (14, 1082, -700, 4, 0), (0, 1944, -815, 4, 180),
    (4, 1065, 18, 4, 0), (3, 1065, 410, 4, 0), (3, 1065, 535, 4, 0),
    # Private library, dressing area and two suites
    (5, -955, 399, 404, 0), (5, -955, 542, 404, 0), (0, 948, -64, 404, 180),
    (2, -1065, -864, 404, 180), (1, -1945, -717, 404, 0),
    (1, -1945, -447, 404, 0), (0, -1415, -42, 404, -90),
    (2, -1065, 453, 404, 180), (1, -1945, 345, 404, 0),
    (1, -1945, 615, 404, 0), (0, -1945, 840, 404, 0),
    # Study, private archive and safe
    (16, 1490, -705, 404, 90), (15, 1940, -900, 404, 180),
    (5, 1060, -800, 404, 0), (2, 1070, 472, 404, 0),
    (7, 1520, 918, 404, -90), (0, 1110, 916, 404, -90),
)
LIGHTS = [
    (0, -274, 374, 785, 49), (0, 380, 662, 800, 55),
    (0, -742, 262, 445, 20),
    *[(x, y, z, 795, 42) for x in (-1480, 1480) for y in (-555, 500) for z in (286, 686)],
    *[(x, y, z, 632, 32) for x in (-698, 698) for y in (-202, 593) for z in (292, 692)],
]
TREES = [(kind, s*x, y) for s in (-1, 1)
         for kind, x, y in (("Cypress", 2130, -1150), ("Cypress", 2590, -2360),
                            ("Olive", 2420, 670), ("Orange", 2450, -401),
                            ("Hydrangea", 2220, -1380), ("Shrub", 2300, -1530),
                            ("Hydrangea", 2490, -1800), ("Olive", 1650, -2940),
                            ("Shrub", 1920, -3000), ("Cypress", 2160, 1220),
                            ("Orange", 1240, 1270), ("Orange", 520, 1270))]


def rows():
    yield "// House Y. Separate plot past the north circuit, measured from the front hall."
    for name in MESHES:
        size = "5600,5100,240" if name == "Court" else "4000,2100,1130"
        yield f"TOWN_MODEL(HouseY/Estate,SM_{name},{ORIGIN_X},{ORIGIN_Y},0,{size},1)"
    for i, (kind, x, y) in enumerate(TREES):
        shrub = kind in ("Hydrangea", "Shrub")
        size = "180,150,100,0" if shrub else "40,40,410,1"
        yield f"TOWN_MODEL(Plants,SM_Lot{kind},{x+ORIGIN_X},{y+ORIGIN_Y},{i*73%360},{size})"
    for x, y, z, r, cd in LIGHTS:
        yield f"TOWN_LAMP({x+ORIGIN_X},{y+ORIGIN_Y},{z},{r},{cd})"
    for model, x, y, z, yaw in CACHE:
        yield f"TOWN_PIECE({model},{x+ORIGIN_X},{y+ORIGIN_Y},{z},{yaw},EStock::HouseY)"
