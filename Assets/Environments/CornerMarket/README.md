# Market Hall and village market

The 36 × 30 m [hall](Hall/HANDOFF.md) is in the TestZone, closed by the player on 27 December 2026. Its footprint is ten times the 12 × 9 m village study. The upper floor is scenery. The south entrance faces the new paved apron. In the north-west corner of the ring, take the stairs at (−9000, 9750) and turn left. The hall centre is (−10600, 13200), measured in centimetres from the town origin.

Launch `Tools/Pryors.ps1 Live -TestZone -CornerMarket` for one local arrival facing the hall. Port 18650 is reserved for its editor bridge. Walk to a visible article, point the dot at it and press **E**. Try the second line of stock, the window from inside and the fruit from outside. Hold **E** at a register or a cash machine. The three checkouts and two machines use the existing furniture rules.

Each of the 5,198 products is a separate target. There are 48 dry bays, 26 open coolers, six window shelves and ten fruit stands. One authority keeps 650 bytes of occupancy bits, including the empty places seen by late arrivals. The visual batches have one instance per unit, in 15 product meshes. A successful transfer marks just that place as taken. The hall remains picked over until the TestZone session is reset. A full pack leaves stock intact. These groceries have provisional sale values and a stack limit of 12. They use field IDs 154–168 and are available in the K loot catalogue.

## Hall sources and checks

- [Displays](Displays/README.md) contains the open fixtures and loose products, including three levels of detail. The [inventory sheet](Products/Groceries.png) was made with GPT Image using the [recorded prompt](Products/Prompt.txt). With Sharp available to Node run `node Assets/Environments/CornerMarket/Products/slice.cjs` then the [V3 build](../../Interface/Inventory/V3/build.cjs). Import only 154–168 with the V3 importer.
- After Architecture and Stock, set `MARKET_GROUP=Expansion` on the existing importer to reuse their materials. It imports the hall with 23 collision hulls, the four stands with simple collision and the 15 collision-free product meshes.
- Run `python -B Tests/market_hall_layout.py`, `python -B Tests/market_stock.py --content` and `python Tools/RunTest.py -n 1 -- Tests/market_hall.py --development` for clearance, catalogue integrity and real input. Captures and logs stay under `output/`.

### Review record, 27 December 2026

The standalone TestZone run in `output/market-hall-e58bb7832bbd` passed on Development module 8679. The runner walked in, took two pasta packets from the same shelf lane, milk from the cooler and window, an apple outside and a tangerine inside. The hall had 5,192 units left and the six groceries had a total base sale value of 71. A register and a cash machine opened independently. The six picks are a sample. The layout check covered all 5,198 positions with the counters and machines in place. The last run of `Tests/corner_market.py` stopped at the second village shelf with full pockets. The test now equips a duffel first and has not been repeated. Multiplayer and the balance of these values remain unverified.

The shop follows the lived-in materials, restrained colour and real scale of the [home reference](../../../Docs/Identity/Reference/home.jpg), the ShopShelf and ShelfGoods studies, and the [item reference](../../../Docs/Identity/Reference/item.jpg) with the V3 liquor bottle for the cutouts.

## Village market

PRYORS TestZone study for player review. The previous market footprint is 12 × 9 m, centred at (−7500, −1100) cm from the town origin. The entrance faces the street along +Y. From the entrance to the practice ground, follow the road towards the village and look for the produce under the two awnings. The sign is translated by the town at runtime. The upstairs flat is exterior scenery.

### What to try in the village

Walk between the low runs. Face either dark shelf at the back left and press **E** to collect its contents. Leave room in the bag. Hold **E** at the till on the right, the fridge against the left wall or the cash machine in the far right corner. Move more than six metres away to allow an opened fixture to reset. Each shelf rolls its own set of ten. Both first sets together include eight bottles. The cooler at the back, the fruit and the dry goods in the two aisles are fixed stock.

The [amber bottle](Bottle/CONTROL.md) is a shelf appearance for the existing item 112. Its inventory icon, dimensions in the bag, value, pickup and hand animation remain shared. Its front faces +X on the board. The other goods use the existing inventory models. The till rests on the counter 105 cm above the floor.

## Sources

- [GPT Image study](Concept.png) and [input](Prompt.txt). The reference for the bottle and its input are in [Bottle](Bottle). No rendered image is used as scene geometry.
- Porto street shops informed the tiled elevation and produce at the door. See [A Pérola do Bolhão](https://www.comerciocomhistoria.gov.pt/listings/a-perola-do-bolhao-3387/) and [Casa Oriental](https://lifecooler.com/artigo/atividades/casa-oriental/411123/). The mix of groceries draws on [General Torres in Gaia](https://www.timeout.pt/porto/pt/noticias/a-nova-mercearia-de-gaia-leva-os-sabores-da-aldeia-a-cidade-092821). No external game meshes or labels are used.
- [Architecture](Architecture/README.md) contains the shell, pavement, lit fittings, frames and balcony. [Stock](Stock/README.md) contains the display furniture, produce and packaged goods. Their manifests describe the materials, collision and dimensions for the import.

## Rebuild and verify

Run the local Blender builders from their respective source folders. In Stock, run `blender -b --factory-startup --python-exit-code 1 -P build.py -- --rows` as a second pass for the removable rows. Use [the import script](../../../Tools/import_corner_market.py) with the Development editor's `-ExecutePythonScript` through the test queue. It writes the seven village meshes under `/Game/Pryors/Environments/Interiors/CornerMarket`. Omit `MARKET_GROUP` for the whole family or set it to `Architecture`, `Stock`, `Bottle`, `Rows` or `Expansion` for a single source. Rows reuse the stock atlas. The shell requires all 15 authored convex hulls for the open ground floor. Stock uses the ten boxes in its manifest. The bottle and rows have no collision.

Run `python Tests/testzone_town.py` and `python Tests/town_loot.py` for the plan and shared stock rules. After the combined Development build run `python Tools/RunTest.py -n 1 -- Tests/corner_market.py --development` to check the doorway, loot, opened states and refill. Keep the player review in Unreal.
