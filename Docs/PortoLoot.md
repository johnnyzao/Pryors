# Porto loot

The player approved connected robberies, simultaneous destinations for carried keys, and bringing keys home for later visits on 31 December 2026. [Wave one](PortoLoot.csv) specifies 60 additions. Names, placement, prices and probabilities are design inputs for testing. The sheet does not add items, rooms, art or translations to the game.

## What a player can do

Find a key in a modest home. The map shows where it works. Keep searching for another lead, risk the trip now, pass the key to a teammate or leave Porto with it via an outer bridge. There is no payout for leaving. A later visit can start with one selected key and the rest safe at home.

## Random hiding places

The player requested random furniture across Porto on 1 January 2027. The server shuffles both credentials and eligible closed furniture once per world. Drawers, wardrobes, desks, cabinets, lockers and safes compete for placements, with unused buildings preferred. Normal access requirements still apply. The guaranteed first drawer stays untouched. Each piece gets at most one of the new credentials. No redraw occurs on interaction, pickup or reconnect. A repeat between independent matches is possible.

Where possible, one draw in three tries a previously seeded destination safe, locker or file cabinet first. Only earlier credentials can become prerequisites. This allows successive discoveries without any circular dependencies. A spare goes into separate ordinary furniture, outside the primary building when the primary is ordinary. Buying, carrying or storing a key never changes its target. The map shows where the key works, never where to find it.

## Reading the sheet

- Each **Ref** identifies one new design. The first 24 rows open distinct locks, followed by 36 saleable items. References are local to this sheet. They never substitute for the persistent inventory kind, physical item ID, site number or lot number.
- For credentials **Source** and **Placement** in the CSV are historical design examples only. For saleable items **Source** still selects the destination container.
- **Destination** names the lock for an Unlock row. A Lead identifies the destination of a matching credential. The document neither opens it nor guarantees a key in the same piece of furniture.
- **ChancePct** controls the initial roll for each item. Capacity and availability can prevent placement. The server only distributes new credentials for existing locks with ordinary rewards.
- For competition, allow at most two newly seeded physical copies per lock per cycle. After the first successful placement, try one spare in another eligible piece of furniture in a different building. For the initial tuning pass use 10% for that spare. This separate test parameter does not alter the CSV's primary percentages. Include previous-visit keys when measuring contention. Never count them as fresh server spawns.
- **Width** and **Height** use unrotated inventory cells. Each row represents one physical unit with its own item ID. Rank uses the four existing tiers. All credentials are 1 × 1 and unsaleable. Preserve ordinary container timings and protect guaranteed starter cash, alarm rules, mission cargo and scripted stock. Use [the existing exchange rules](Heists.md) when replacing cash in a current site. New rooms need their own ordinary stock budget.

## Existing Porto reserves

Keep the [13 finds and six credentials](../Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoFinds.h) separate from wave one. Preserve the [approved drawings](Identity/Reference/PortoItems.png). A new warehouse near Bolhão never opens the gallery safe. The ageing cellar is separate from Beira-Rio, and the club archive is separate from the trophy vault. Keep the two TestZone house keys and their doors unchanged.

The [server placement](../Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoKeys.inl) keeps a direct house route for each active reserve. Each second copy independently has a 50% chance to try a store safe first, with a home fallback when no suitable safe has room. The roll belongs to the slot and survives retries. A drawer in H2–H6 can supply a shop key (102–104), the corresponding shop safe can supply a landmark credential, and that credential opens the reserve. The medical pass (105) leads to the hospital. These ten credentials are separate from the 24 new credentials.

| Existing credential | Destination | Reserved stock |
|---|---|---|
| 181 | São Bento locker | Stationmaster's watch |
| 182 | Bolhão gallery safe | Merchant's ledger |
| 183 | Livraria Lello cabinet | Signed first edition |
| 184 | Beira-Rio cellar | Reserve wine |
| 185 | Casa da Música archive | Concert master recording |
| 186 | Estádio do Dragão vault | 1987 and 2004 cups |

Keep the one 1% stadium roll per match. A previous-visit card must never force a roll or reveal by its map mark whether the cups spawned. The same rule applies to other conditional finds. A failed attempt at an absent or already opened reserve costs nothing. With the matching card, a single successful unlock covers both cups. Each cup remains separately collectible.

## Physical key rack and ownership

The home rack is an interaction with stored credentials in the owner's private house. It shares the home storage records and capacity. Each hook represents one stored physical key or card. Keep it separate from the guild cabinet. Use the existing storage gestures for depositing and withdrawing items. A full destination leaves the item where it was. The local private house uses six wooden rails with ten hooks each. The two locker grids supply the slot order. Other items in a locker still reserve their cells. The four approved shapes have individual meshes. Other credentials use existing key meshes or cards. The wall is unavailable during raids and online play. The separate guild cabinet does not share these records.

1. On a successful outer-bridge exit, persist carried items once. Deposit a credential at the rack to remove it from the carried set. Storing and retrieving it must move the same record. Never mirror the item into a second reward or account balance.
2. Select the keys for the next trip before departure. Restore their kinds and quantities on arrival. Leave the remaining keys at home. Old saves with no keys must load unchanged.
3. Show one destination per distinct carried lock on [Paper II](Identity/Reference/PaperII.png). Dropping the last copy, transferring it, losing it on death or storing it clears the owner's mark. The recipient gets the mark on confirmed pickup. A second copy keeps the mark active. A key lying in a bag or vehicle gives no player the mark.
4. The server checks ownership, range, the matching lock and its current state at completion. Spend one copy only on the first successful opening. If two people finish together, the second keeps their key. A remaining copy can go home. Never disclose other players' keys, positions or loot state.

## Economy and expansion

Indicative total base value per new stocked location, including ordinary goods, before buyer adjustments. Measure typical outcomes separately from exceptional draws. These ranges leave existing [site payouts](Economy.md) intact.

| New location type | Target credits |
|---|---:|
| Poor flat | 100–500 |
| Ordinary flat | 300–1,200 |
| Small business | 500–2,000 |
| House | 1,000–3,500 |
| Warehouse | 1,500–5,000 |
| Luxury home | 3,000–8,000 |
| Collector's home | 5,000–15,000 |
| Special reserve | 7,500–25,000 |

The 350-item target covers the whole Porto loot catalogue, excluding weapons, vehicles and clothing. Count each existing eligible kind once before scheduling additional work. Classify the medal under antiques for this wave. It can also interest a football buyer without counting twice.

| Family | Target | Wave one additions |
|---|---:|---:|
| Household | 35 | 10 |
| Electronics | 35 | 0 |
| Jewellery | 30 | 8 |
| Antiques | 25 | 6 |
| Art and culture | 20 | 0 |
| Food | 30 | 3 |
| Wine and beverages | 20 | 3 |
| Football | 20 | 0 |
| Documents | 20 | 6 |
| Tools | 25 | 0 |
| Contraband | 20 | 0 |
| Keys and cards | 50 | 24 |
| Exclusive collectibles | 20 | 0 |
| **Total** | **350** | **60** |

### First balance check

The historical fixed-source baseline below does not predict the randomized routes. An isolated spreadsheet simulation drew each CSV row in file order using Python `random.Random(310012).randrange(100) < ChancePct` for 10,000 cycles. Each cycle started with all six sources stocked. A credential counted as reachable only if it and all its ancestors succeeded in that cycle. This excludes spares, earlier visits, competition, capacity, ordinary stock and travel time.

| Route from H3 | Reachable cycles | Share |
|---|---:|---:|
| Sé flat | 2,613 | 26.13% |
| Bolhão warehouse | 1,039 | 10.39% |
| Foz villa | 169 | 1.69% |
| Gaia garage | 61 | 0.61% |

In [the same 10,000 draws](../Tests/porto_loot_routes.py), the football archive was reachable in 43 cycles from scratch, 136 with the café key, 387 with the former player's key, 830 with the changing room card and 2,467 with the club office card. Each comparison starts with one carried credential and skips its predecessors. The merchant warehouse averaged just 72 credits from new saleable goods per stocked cycle. Container 07 relies entirely on existing goods. Both need ordinary stock for a worthwhile stop. These are design checks only. They do not measure Unreal placement or player earnings.

## Integration order and acceptance

The player chose the four [V3 route keys](Identity/README.md#icons) as modelling references. Use the approved PNGs for R02, B02, R04 and B08, including the flat blade on the garage key. [The runtime catalogue](../Source/Pryors/Gameplay/PryorsPortoItems.h) assigns kinds 188–247 in CSV order. The first 24 are credentials. The other 36 have sale values, including six documents which give directions without unlocking anything. Each new destination refers to a lockable container in an existing interior. Its name describes the route and does not imply a separately modelled building. The map and minimap use the replicated container position and the viewing player's carried inventory. The location data contains no stock or opening state.

The inventory originals and shadowed textures are in [Inventory V3](../Assets/Interface/Inventory/V3). Run the [saved package checks](../Tests/porto_packages.py) with the Unreal Python commandlet through Tools/RunTest.py, passing -CheckInventoryIcons, -CheckPortoKeys and -OnlyIcons= followed by IDs 188 through 247 separated by commas. Run Tests/porto_key_trip.py with one editor and Tests/porto_access.py with two through the same queue.

### Random placement checks

Two Development runs in the root (`output/porto-access-5yltc2ag` and `output/porto-access-0dldssyu`) and one isolated run (`output/porto-access-6prcdjq4`) passed with two players each. The test forces all 60 item rolls and an extra S� key in another freely searchable home for the contested opening. It checks each lock, the dependency graph, guest privacy, cancellation and a single successful debit. The two root runs changed the hiding place of 23 of 24 credentials. Production draws remain independent across matches.

### Development evidence

Before the random placement change, the two-player run in `output/porto-access-q2aqnks2` forced all 60 primary rolls and one extra R02. Both players received 24 distinct positions. The server verified reach at each lock and checked six leads. It rejected a missing key, preserved a cancelled attempt and consumed one copy on a contested opening. The H3 route yielded B02, R04, B08 and finally J07. These were assisted standing positions, not a continuous navigation playthrough. The separate regression run in `output/porto-loot-09lw0g1r` covered 41 existing sites and 168 supports with one guest transfer.

All nine automation checks in `output/porto-key-trip-a3eixy8o/trip.log` passed. The two launches in `output/porto-rack-0qeq59sa` used one private profile to deposit four keys and a card, restart, verify the occupied hooks and retrieve all five exactly once. The wider first rail overlapped the car poster. A 70 cm rail at 7 cm pitch left clear space on each side in the first house. Other layouts have mounting checks only. Run [the rack probe](../Tests/porto_rack.py) to repeat the transfer and capture checks.

### First route import checks

The Blender and GLB sources are in [PortoKeys](../Assets/Equipment/PortoKeys). Preserve the original scale, with the pivot inside each eye. Disable Nanite on import and compare the resulting first level against the original GLB. The default fallback reduced B02 from 1,800 triangles to 992. Enlarging the import did not solve this. The in-memory Unreal check in `output/porto-asset-test-d9e6c83a8bf64368b1d8504d7ed906e3/import.log` retained all 5,632 triangles and loaded 60 inventory textures plus one rack illustration. That first test was transient. The later import grouped the three aligned parts of each R04 and B08 into one mesh without changing their vertex buffers. A fresh editor verified the 60 saved textures and four saved meshes in `output/porto-asset-test-0a19cfba4ce14404bbe4da1dccec6186/import.log`.

| Key | Length in mm | Triangles | Clear square through eye in mm |
|---|---:|---:|---:|
| R02 | 57 | 1,744 | 4.78 |
| B02 | 75 | 1,800 | 3.55 |
| R04 | 65 | 1,376 | 4.85 |
| B08 | 64 | 712 | 5.98 |

Use a connecting ring for the rack study. A 4 mm square hook alone does not clear B02. A separate 22 mm centreline diameter ring with 1.4 mm wire cleared all four eyes in a static mesh check. Verify the final hanging contacts after the rack is approved and built.

Before the random placement change, the two-player run in `output/porto-loot-ubbq172p` checked 41 sites and 168 supports. The guest was denied before obtaining key 182, then withdrew the ledger once. The server consumed one key. A second copy of card 185 appeared in the first shop safe. This test forced the landmark finds and does not measure live odds.

1. Verify the six existing credentials first. In a two-player Development session, carry two different keys and a duplicate, drop one copy, transfer the other, lose a bag, recover it, leave Porto, store one key, restart, withdraw it and enter another server. Check both players' maps, inventory and storage after each step. Test a failed unlock and a simultaneous unlock. The total physical count changes only on genuine spawn, consumption or loss.
2. Bind one complete route, beginning with H3. Verify that every planned entrance, source container and ordinary reward actually exists in Porto before enabling its parent key. Track exact lot, entrance and lock per target. Existing scenery, a named building or a TestZone interior alone cannot satisfy this check.
3. Keep all existing IDs stable. [Field item kinds](../Source/Pryors/Gameplay/PryorsFieldGrid.h) are eight bits. Before the wider catalogue exceeds available kinds, validate a migration or persistent variant field across storage, replication, saves, sale, drops and Admin. Never truncate a design reference into a byte.
4. For each playable addition, register the English name, matching European Portuguese translation, field dimensions, value, rarity, approved V3 icon, physical model, pickup, sale or unlock action and Admin K entry together. Review against [Identity](Identity/README.md). Run language and icon checks, then verify the item in Unreal.
5. Before extending the chain, sample 10,000 seeded stocked cycles per source. Record primary and spare frequencies separately, empty destinations, median and upper-decile sale value, credits per cell and how often two players reach the same lock. Confirm that replaying a transfer or reconnect never creates stock.
