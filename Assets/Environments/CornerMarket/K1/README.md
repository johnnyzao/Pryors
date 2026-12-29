# K1 · Rua de Passos Manuel

Approved [exterior](K1Exterior.png) and [interior](K1Interior.png). Reuses the TestZone hall architecture, shelf meshes and stock atlas. [build.py](build.py) builds the shell in Blender 4.5 from the sibling Architecture workshop. Use MARKET_GROUP=K1 with Tools/import_corner_market.py through the queued editor. The original hall stays unchanged. lot.json is the Blender placement reference. The runtime uses PryorsK1Plan.h in the same display order and generates the slots with PryorsMarket.cpp.

## Fit

Site 6 in PortoGaia only, building 232. Use the site transform at (19458.3, -69565.2, 4500) cm, yaw -160.661 degrees, with a local offset of (0, -80, -3.5) cm. The 25.8 × 17.6 m walls, 26.20 × 19.5075 m overall envelope and 4.40 × 3.12 m doorway retain the original scale. Side clearance is 40 cm, rear clearance about 9 cm and pavement clearance 40 cm within the 27 × 20 m lot. No rear door. The overhanging gutter stays within the rear boundary.

Tests/porto_k1.py checks 107 terrain triangle bounds and 1501 samples, including both sides of the door and the pavement edge. All source heights are 45.000 m. A 3.5 cm embed places floor and pavement at 45.005 m. Neither terrain nor the street or neighbouring lots change. Verify the cooked level separately.

## Runtime

The city house keeps the original register, merchandise shelf and locked safe as its three heist containers. The second register and the ATM are fixed fittings. The grocery actor places the shell, translated MARKET sign on the left enamel panel, 15 lights and 41 displays. It synchronises 2274 groceries in 285 bytes of occupancy and shares the house alarm and refill cycle. The delivery destination is in the rear aisle.

Run python -B Tests/porto_k1.py and python -B Tests/market_stock.py --content. After a successful queued Development build use python -B Tools/RunTest.py -n 2 -- Tests/k1_visit.py --development --port 18676. Keep captures and logs in the test output. Check camera shoulders, opposing traffic, both directions, actual pickup input, catalogue and replication.
