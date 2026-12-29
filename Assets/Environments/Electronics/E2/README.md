# E2 electronics shop

[Exterior](Exterior.png) and [interior](Interior.png) are the approved views. The Blender source contains the display arrangement and a ground proxy for the study. Use the existing electronics hall and products in Unreal. Do not import the proxy over the street.

[Placement](placement.json) is on River lot 50 in Gaia. The hall keeps its original scale. Both thresholds are 4 cm above the pavement. The minimum plan clearance at the front of the lot is also about 4 cm. The two measurements are independent.

The Porto electronics subsystem removes the matching scenery shell and adds the hall, lights and sign at startup. The authority installs the shop fixtures. Site 29 has an independent transform. The five routes run in both directions at two speeds in the [network check](../../../../Tests/porto_e2_network.py).
