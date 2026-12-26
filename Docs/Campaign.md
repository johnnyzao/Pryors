# The missing ledger

Open the city map, choose Missions and cycle through More missions. Police and civilians start on the mission board. The last page shows the current lead, trader standing and non-combat perks. The first 18 jobs remain available independently. All players must qualify individually when a shared job closes.

## Original missions

| Role | Mission | Objective |
| --- | --- | --- |
| Thief | First Night | Rob an untouched small house and sell the stolen goods at the dock. |
| Thief | Shopping List | Carry cash, a lockpick and silk from three distinct sites at the same time. |
| Thief | Quiet Hands | Empty the drawers, wardrobe and safe of one untouched small house without raising an alarm. |
| Thief | Smash and Run | Bring a crowbar, break four jewellery displays and escape within 45 seconds. |
| Thief | Night Shift | Steal hospital antibiotics without being seen by cameras. |
| Thief | Wrong Painting | Match the clue to a painting in one of three wardrobes. |
| Thief | Special Delivery | Drive the special cargo from the warehouse to the dock in an undamaged Proxity Hauler. |
| Thief | Lost Evidence | Use a police pass to steal the evidence bag from the police station. |
| Thief | Inside Job | Steal cash, take a phone and visit the bank counter. |
| Thief | Captain's Safe | Bring a lockpick and drill, open the yacht safe and leave via the marina. |
| Police | Patrol | Visit all four assigned houses in any order, on foot or by car. |
| Police | Alarm Response | Reach the next alarm in under 60 seconds. |
| Police | Recovered Goods | Take confiscated loot back to the police station. |
| Police | Stakeout | Guard the marked site for three continuous minutes. |
| Civilian | Pharmacy Run | Collect medicine from the hospital and deliver it on foot to both assigned houses. |
| Civilian | Bank Parcel | Collect the parcel at the bank and deliver it to the dock. |
| Civilian | Shop Restock | Take dock supplies to a robbed corner store to speed up its restock. |
| Civilian | Good Witness | Report a wanted thief and have police arrest that player within 30 seconds. |

## Story

A ledger stolen from the hospital links the docks to two patients and a false police report. Complete First Night (thief), Pharmacy Run (civilian) and Patrol (police). The journal recognises any of these leads already found. The next completed choice locks the route. Both offers warn of the consequence.

| Choice | Consequence | Final job after the choice |
| --- | --- | --- |
| Inside Job | Ksum hides the ledger. Vera stops selling bank passes. | Steal the police copy in Lost Evidence. |
| Recovered Goods | Vera takes the ledger. Ksum stops selling police passes. | Help secure a conviction in Good Witness. |

Ksum sponsors thief jobs and private operations, Vera sponsors police work and Rui sponsors civilian work. First completion gives the sponsor two points and an allied sponsor gives Rui one. Failure or cancellation costs one, except when the target simply becomes unavailable. Repeating a job repairs standing up to two. The route adds two with the chosen sponsor and subtracts three from the rival. The range is -5 to 10. Ksum's separate phone history stays intact.

At two points, the market's tool tab for thieves sells a police pass from Ksum for 3,200 cr or a bank pass from Vera for 3,600 cr. Rui cuts normal tool prices by 10%. Rival bans override standing. Existing pass loot remains available. The first two leads reduce cancellation time from 120 to 60 seconds. Finishing the story cuts normal tool prices by five additional percentage points. Neither perk changes combat.

## Contracts and private operations

Thief page five offers Clean Work (three headshot eliminations), Smoke and Silence (two through smoke) and Fight in the Fog (one while blinded). Each target must be a distinct human opponent outside the squad. Only the server's final credited elimination counts. A revival does not count. A new run starts empty.

Press P on the destination map to enter Pipas. Use the counter at the drive-in to launch the current operation. Private operations run on the local TestZone block with NPCs. Stolen Ledger targets courier 02 and Missing Hospital Shipment targets courier 05. Return to the ferry on foot. Death loses carried gear and permits a retry. Private operations do not write to a remote city account.

## Cosmetic catalogue

Edit [DefaultGame.ini](../Config/DefaultGame.ini) under `[Pryors.QuestCosmetics]`. Keep each key stable. All 23 values start at `undefined`. A future value must start with `cosmetic.` followed by a catalogue identifier. Restart to reload. `UHeistMissions::CosmeticFor` resolves completed jobs on read, including older completions. No item or currency grant runs on completion. The wardrobe still needs a matching catalogue entry and consumer when the first real cosmetic is chosen. Ordinary sales, arrests, work outside missions and salaries retain their own rules.

The authority writes completion bits, branch and standing under `Saved/Campaign`. Standalone uses local.txt. Authenticated network players use their verified social identity on that server. Guests without a verified identity have session-only progress. There is no cross-server synchronisation. Probe tests use their own save path under output.

## Regression

- Compile Tests/quest_campaign.cpp as C++20. Check both choices, out-of-order jobs, duplicate victims, repeat recovery, prices and zero payouts.
- Run `python Tests/languages.py` and `python Tests/phone_page.py`.
- Run `python Tools/RunTest.py -n 3 -- python -B Tests/heist_missions.py --development --port 18463` and `python Tools/RunTest.py -n 2 -- python -B Tests/heist_response.py --development --port 18464`.
- Run `python Tools/RunTest.py -n 1 -- python -B Tests/quest_private.py --development`. This injects the credited kill and the ferry position, so it checks state transitions separately from aiming and navigation.
