# Porto shop windows

The editor survey covers 94 possible shop displays on 19 streets, 42 in
Ribeira and 52 in Gaia. Twelve address the lower quays. These are outdoor
displays against existing V3 shells. The street layer has no vendors, pickups,
new signs, changes to entrances or interiors. Keep the existing playable
markets and their stock independent.

## Refit and check

Use desktop Python with NumPy and Shapely 2.2 from the project root.

    python -B Assets/Maps/PortoGaia/ShopFronts/check_shops.py

After a change to the streets, façades, special sites or terrain, regenerate
with `plan_shops.py --write` and repeat the check. The planner uses the saved
StreetLinks groups and passages, district reservations, service yards, street
relief, door approaches, grass mask and paving triangles. It leaves 2 m of
pedestrian space in front of each shop. It samples the four feet of each
fixture and uses shallower furniture on steeper ground. Check the lowest
shelf separately when changing goods. Its 24 cm opening takes a milk carton,
but a water bottle would pass through the shelf above.

On the loaded PortoGaia level call `install_shops.place(world)`. It replaces
only actors tagged `PortoShopFronts`. The caller owns the save and compares
the result to `install_shops.verify(world)` after reopening. Both report the
accepted lot numbers. The editor checks the wall, floor, overhead space and
approach before placing a group. The furnishings block on their authored
collision. The stock and awnings have no collision. Only furnishings and
awnings cast shadows. Cull limits are 36 m for goods, 72 m for fixtures
and 96 m for awnings.

The offline check writes the candidate polygons, walk lines and camera
stops in centimetres to `output/porto-shops/`. Pair `lots.txt` with
`poses.txt` by line and select installed lots for PortoFootReview. The
first twelve lines sample each trade on each bank. Confirm the clearance
on foot, both shoulders and from a vehicle. Check material warnings,
ground contact, depth, shadows and frame cost in the combined level.
Offline results and an editor test double establish neither native results
nor visual approval.

## Shared sources

Follow the [market exterior](../../../Environments/CornerMarket/K1/K1Exterior.png)
and [street relief](../../../../Docs/Identity/Reference/PortoStoneStreet.png).
The project owns the [market displays](../../../Environments/CornerMarket/Displays/README.md),
[packaged rows](../../../Environments/CornerMarket/Stock/README.md),
[bookcase](../../../Environments/Interiors/Bookcase/README.md),
[shelf](../../../Environments/Interiors/ShopShelf/README.md),
[bottles](../../../Environments/Interiors/ShelfGoods/README.md) and
[crate](../../../Environments/Interiors/WoodCrate/README.md).
The books use the existing town-room rows. The three coloured cloth
canopies reuse the Foz street kit. All remain instanced with their original
materials. No mesh, texture or external resource is imported.

The Foz canopy already has an underside. From the original oblique foot
positions the 17.5 degree fall hid almost all of it behind the front hem.
The reduced 7.6 degree fall keeps the rear attachment at the same height.
Each end now has a steel section and a diagonal brace. A crossbar joins them
behind the hem. The five narrow inserts share one batch per bank, using the
engine cube and the existing painted bridge iron. They follow the canopy
cull limit, with no collision or added shadow pass. Check both oblique
directions when changing attachment height, fall or reach.

## Combined installation

PortoGaia revision 6fe6b76e9478 retained all 1,772 actors from 023bf736ed72.
Run the installers in order with the loaded world, then verify all three
after reopening the level. Compare the original access, junction, furniture,
laundry and service yard checks before publishing a new revision.

| Layer | Locations | Visible instances | Batches |
| --- | ---: | ---: | ---: |
| ShopFronts | 94 | 4,226 | 74 |
| [Terraces](../Terraces/README.md) | 40 | 698 | 16 |
| [StreetActivity](../StreetActivity/README.md) | 41 | 109 | 30 |

The count includes 470 metal canopy supports and excludes 79 hidden contacts.
Existing scenery excluded Street33_1. The 134 tables and 404 chairs passed
538 contact probes. The 82 paired player views cover a sample of the sites.
The centre and river routes passed 35 checkpoints. Box 1 at site 4 and box 2
at site 25 remain unreachable in the house audit as before this change.
Three 1600 × 900 views with 720 frames per version on the same Development
module measured 6.384 to 6.447 ms median and 7.496 to 7.612 ms at p95.
