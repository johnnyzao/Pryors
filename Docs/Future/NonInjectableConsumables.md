# Adrenaline and Regenerator

## Selected roles · 22 December 2026

The player chose two pharmacy kits. Each combines a carton, vial and syringe in one inventory entry. The player liked the labelled V3 study. Red ALVION is Adrenaline and green ORVEX is Regenerator. Both are available in TestZone via K → Equipment. Legendary slot colour is provisional. Acquisition outside the trial and final balance remain open. The earlier non-injectable brief below is historical. Keep Syringe as the only downed self-revive.

| Item | Purpose | Provisional test values |
| --- | --- | --- |
| Adrenaline | Prepare for a short exposure or survive a retreat | 2.5 s use, restore up to 40 missing HP, grant a separate 25 temporary HP for 15 s. Ready again after 15 s, when the bonus ends |
| Regenerator | Recover a large deficit over time | 80 HP over 8 s, capped at 100. Start with the same 2.5 s use for comparison |

Keep all timing and amount settings in one server-owned rules table. No weapon damage changes. First trial in TestZone via Admin K, two horizontal cells per kit. Keep shop and loot distribution out of the balance trial. Preserve existing save IDs and check stock encoding before adding entries. The current trade stock already uses 62 bits.

### Proposed checks before integration

- At 30 HP Adrenaline gives 70 permanent and 25 temporary HP. At full health allow 100 + 25. After armour, absorb 10 damage with the bonus and let the remaining 15 expire without reducing permanent HP. A 40 damage hit on 70 + 25 must leave 55 HP. Resolve expiration on the server before damage at the deadline.
- At 10 HP Regenerator reaches 50 after four seconds and 90 after eight. At 70 stop at 100. Reject full-health use. Initially follow Pills and stop remaining recovery on health or armour loss. Test that interruption after four seconds keeps the 40 already granted.
- During application cancel on damage without spending stock. Consume once on completion. Reject duplicate requests, simultaneous timed effects and overlap with Pills. Clear effects on knockdown, death and respawn. Reconnect must never replay a heal or reset a live cooldown. Check solo and two clients under latency. Compare inventory counts and separate health values on server and clients.

The trial uses field-only IDs 22 and 23 with no stock encoding. Run python Tools/RunTest.py -n 1 -- Tests/medical_kits.py output/medical-trial-run with a fresh output directory. The HUD number includes temporary HP and the health bar tracks permanent HP. Vial preparation and injection animation are deferred.

## Archived brief and earlier alternatives

Requested on 22 December 2026. Open design study for gameplay and inventory. No live item, art, tuning or implementation has been approved.

Investigate the player needs behind the two injector references in the inventory study. Confirm the actual effects first. The icon names alone do not establish effects, timings, recovery or availability when downed. Explore original non-injectable items that fill useful gaps in Pryors.

1. Compare existing Pills, Medic kit, Syringe and speed boost mechanics. Record overlap, restrictions on use, solo and team effects and counterplay.
2. Present at least two distinct non-injectable forms with a proposed action, benefit, cost, duration, cancellation rules and visual cue. Include a reason to choose each over current items.
3. Before implementation, agree the role with the player. Plan server-authoritative tests for interruption, stacking, cooldown, death, reconnection and repeated use. Include the V3 icon, Admin catalogue, languages, interactions and animation checks if approved.

## Findings · 22 December 2026 · In review

The local inventory study contains `injector_1.png`, `injector_2.png` and an `Injector_Hp` model name. These identify assets only. No verified mapping from file suffix to rarity.

The external inventory study reports rapid health recovery and lists Epic and Legendary variants. The following figures were reported in a December 10 guide using November 6 data.

| Variant | Use while moving | Subsequent recovery | Purchase |
| --- | --- | --- | --- |
| Epic | 0.9 s | 40 HP over 5 s | $2,000 |
| Legendary | 0.9 s | 80 HP over 5 s | $6,000 |

Both sources agree on prices. Exact timings and amounts come from one secondary source, without a current build test. Downed use, stacking of effects, damage interruption and cooldown remain unverified. Neither source establishes a speed bonus or self-revive. The design inference is that the player buys a shorter commitment while escaping. The higher tier buys twice the recovery for three times the price.

## Pryors baseline

Source review only. See [use and recovery](../../Source/Pryors/Gameplay/PryorsTradeUse.cpp), [movement and stock](../../Source/Pryors/Gameplay/PryorsTradeRules.h), [pace](../../Source/Pryors/Gameplay/PryorsCharacter.cpp), [down rules](../../Source/Pryors/Gameplay/PryorsDownRules.h) and [squad handling](../../Source/Pryors/Gameplay/PryorsSquad.cpp).

| Item | Personal effect | Limits and opponent response |
| --- | --- | --- |
| Pills | 2 s to use, then up to 50 HP over 4 s | Requires missing health. Cannot repeat during recovery. Push before the ticks accrue. Going down ends recovery. |
| Medic kit | 5 s to reach 100 HP | Requires missing health. Long window to interrupt before any gain. |
| Cocaine | 3.2 s to gain 15% movement speed for 10 s | Ready again 12 s from completion. Intercept the route or wait out the boost. No healing. |
| Syringe | Downed only, 4 s to stand with 100 HP, crawling allowed | Carrying one enables knockdown even alone. Damage interrupts. A teammate can instead revive in 5 s for 75 HP. Both actions pause the normal 30 s bleed timer and exclude each other. |

The first three permit movement and vehicle use while active as a player. A loaded Duffel4 above six units adds 0.5 s to their use times. Losing health or armour during application interrupts and keeps the item. None directly buffs a teammate. Without a standing teammate or syringe, lethal damage eliminates the player immediately.

## Two alternatives for player review

All numbers below are fictional tuning proposals. Try one at a time. Both require missing HP, on foot and upright or crouching, with walking allowed. Spend one unit only on server completion. Damage to health or armour, sprinting, jumping, firing, switching items, entering a vehicle or going down cancels application without cost. Allow firing immediately on cancellation. Cap HP at 100. Neither changes armour, pace, bleed or revive eligibility.

### A · Breakseal strip (recommended)

Tear a sealed strip and press it across the forearm. The exposed strip remains visible during recovery. Apply in 0.8 s, then gain 5 HP each second for six seconds. Allow sprinting after application. The next damaging hit ends remaining ticks. Two per slot, 20 s personal cooldown from completion. Block mutual overlap with Pills during either recovery.

A solo runner can use a short break in pursuit. A teammate can cover the retreat to protect the ticks. The first 5 HP arrive at 1.8 s. Pills have yet to finish at that point, but deliver 20 more HP overall and pack six per slot. A pursuer can erase the entire benefit with an early hit. Risk of frustration if the strip rarely pays out.

### B · Snap foam pouch

Crush a two-part pouch and press the foam onto the sleeve. A raised foam pad remains visible for the effect. After 1 s grant up to 25 temporary HP above current health for 8 s, with combined health capped at 100. After armour, spend temporary HP first. Expiry removes only the unused bonus. One per slot, 30 s personal cooldown. Block other healing during the effect and use during Pills recovery. Hits after completion deplete the pad without cancelling it.

Choose this to cross an exposed street or cover a teammate immediately. An opponent can wait eight seconds. No lasting gain, and a second health pool complicates damage reporting and replication. Defer unless players specifically want protection before exposure.

## Decision and acceptance plan

Ask the player to choose between recovery during retreat and temporary protection before crossing, or keep the current inventory. Prefer A first. It tests a timing gap without adding another damage pool. Do not introduce two potency tiers before measuring demand.

After approval, compare A with Pills in Development TestZone at 40 HP, light load, solo and with a covering teammate. Start use at cover entry. Force a shot at 1.2 s, then repeat with 6 s of cover. Expect A to retain recovery after the early shot and Pills to cancel. At 6 s without interruption expect 65 HP with A versus 90 with Pills. Repeat with incoming damage at 2.5 s and check A grants exactly 5 HP before damage and zero after. For B verify 65 combined HP at 1 s and 40 at 9 s without damage.

- Run through the project build queue and Tools/RunTest.py with server and two clients. Compare authoritative inventory, HP and deadlines against both clients. Interrupt before, at and after completion. Resolve same-tick damage before completion. Duplicate requests must spend once.
- Reject overlapping uses, repeated use before cooldown expiry and attempts while downed. Test both orders with Pills, kit, speed boost and teammate rescue. Death clears pending effects. Reconnect cancels unfinished use, preserves committed deadlines within the same life and never replays ticks or refunds spent stock. Verify expiry and repeated use at the exact boundary.
- Check pickup, transfer, drop, hotbar, full slots and cancellation on interaction conflicts. Register the canonical ID and My Base Admin K spawn. Verify V3 transparent icon and neutral card at 64 px, Orbit progress, English keys and exact pt-PT mappings with python Tests/languages.py. Validate weapon transitions, hand contacts and cancellation frame by frame in third person on both shoulders before delivery.
