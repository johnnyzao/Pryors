# PRYORS · Progress server, plan

Written on 24 December 2026. **Stage 1 is written and tested on this PC. The game side of stages 2 to 5 is written and never ran: nobody opened the game with it. Nothing was published or paid for.** It exists so that the [wipe](Wipe.md) can count. The newspaper and, later, the street of houses need the same server.

## Where things stand

| What | Today | Problem |
|---|---|---|
| Money and equipment | `Saved/SaveGames/Base-v1.txt`. The player's game hands this profile to the match when it joins | Editing a file gives money |
| House, storage and plantation | `Farm-v1.json` on the player's computer | The same |
| Police file, shelf, trust | Files on the player's computer. The match decides what is proven, but does not keep it | The same |
| Matches | A player hosts the room, or a local server that only accepts this computer | Whoever hosts can change anything |
| Player identity | Guild service: credentials, signed proofs, SQLite, tests. Local, never published | A good base to grow from |

**A database alone does not stop cheating.** If a player's computer runs the match, it can report false sales. Two pieces are needed: a service that keeps the progress and match servers that we run.

## Integration checks for online progress

Engineering and QA, 29 December 2026. Local checks passed on the working tree starting at 168349c80cae. Concurrent work moved main to 3347f4f50dc8 during validation. No release. Keep the service ahead of the game. Apply schema.sql and progress.sql before the handler, then confirm save receipts before updating match servers. Never downgrade a running service underneath queued saves.

The local service passed 53 cases including a deterministic SQLite restore and repeated confirmation. The timed restart test recorded zero lost replies. Development module UnrealEditor-Pryors-7637.dll (SHA-256 2AD810123C5F1E01ECC5CE130FD384FB7A72545457AC78EC86DBD97C8F042886) ran Tests/progress_visit.py (practice, city admission and logout), Tests/guild_social.py (three peers and service interruption) and Tests/progress_queue.py (five pending saves, three archived together). Local evidence under output/ is visit2925ab0f964c, guilda1204a9453 and progress-queue-19a051155c8641babcf260574badad43. Two-player trade in a live city, remote infrastructure and production backup recovery remain separate checks.

| Context | Authoriser | Permitted durable effect |
|---|---|---|
| Practice, TestZone, hosted Alpha, standalone admin | Local simulation | Practice data only. No online match writer. |
| Guild member, officer or leader | Guild service | Social operations for the current role. No match writer privileges. |
| Online menu | Progress service | Weapon orders, storage moves, burning and ransom payment require no active visit. A successful operation retires the expired writer. |
| Operated city | Dedicated match and progress service | One current visit per player. Repeated joins reuse the temporary seat until the next population count. The match still decides final capacity. |

An online profile reply arriving in practice is ignored. Burning requires a successful profile read within 45 seconds and stops on a failed refresh. The existing display copy remains available. A receipt must identify the queued save and its ordered participants. Missing confirmation leaves the original pending. A permanent refusal archives the whole group and later groups sharing participants, transitively. Independent groups continue. An archived group requires operator reconciliation against committed service state. Never resubmit a subset automatically. A disk write failure blocks later journal writes. Until storage recovers, in-memory changes are not crash durable.

Run the Guilds Node tests including the SQLite restore case. Confirm one item and one reward after retry. Report observed interruptions separately from scheduled restarts. Then run `python -B Tools/RunTest.py -n 1 -- Tests/progress_queue.py` with the matching Development build. It uses synthetic journal entries and loopback receipts, without a real player profile. Check live city admission and transfers separately. The journal check alone cannot certify city gameplay.

## Design

**One service, grown from the guild one.** Same identity, Node code and schema that run locally and on Cloudflare (Worker and D1). Progress gets its own module and tables. Premium credits and real money stay apart, as in the [store architecture](PremiumShop/Architecture.md).

**Only our match servers write.** Each has its own key, which can be revoked. The player's game only reads, and asks for actions of the menu that the service itself checks, such as burning.

**Two kinds of progress, never mixed.**

| | Online | Practice |
|---|---|---|
| Where | Our match servers | TestZone, solo and rooms hosted by players |
| Kept in | The service | The files of today |
| Heat, burning, ransom, newspaper, raids | Yes | No |

### One visit to the city

1. The player shows the signed proof of identity that guilds already use.
2. The match server opens the visit. The service hands over the profile and marks it in use, so the same player cannot be in two matches.
3. Sales, purchases, proven charges and trust are sent as they happen. Each carries a unique number: repeating it changes nothing.
4. What players carry is saved from time to time, everyone in the match together. Saving them one by one would let an item given to a friend exist twice after a crash.
5. The visit closes when the player leaves. If the server dies, it expires and the last save counts.

### What is kept

| Group | Content |
|---|---|
| Profile | Credits, file number, theme, total sold in this file, fame, version |
| Movements | Every change of credits, with reason, match and unique number. Never edited: a mistake is corrected with a new one |
| Belongings | Items, where each is (carried, house, safe) and the house |
| File | Charges with dates, trust, shelf, marks |
| Stolen file | Owner, holder, state, deadline, ransom asked |
| Visits | Match server, start, last save, end |

The balance can never go below zero, and the database itself enforces it. A change and its movement are saved together or not at all.

### Heat and burning

- The service calculates the share of the wharf from the total sold in the file. The match only says what was sold.
- The stolen file has one state at a time: station, with its owner, on the ground, with somebody else, burned. While its owner has it, in the city or in the basement, nothing leaves the owner's house. Losing it unlocks the house.
- Burning is one single operation: it saves a copy, clears what goes, keeps what stays and opens the next file. It never stops halfway.
- A ransom leaves the owner's balance, part goes to the holder and part leaves the game, in the same operation as the return of the file.

### When it fails

- The match goes on. The match server keeps what was not sent on its disk and sends it later, with the same numbers.
- Nobody enters a new online match until the service answers.
- The menu shows the last progress as out of date, never as zero, and does not allow burning.
- Daily copies, and a rehearsed recovery before anyone else plays.

## Stages

Each one ends with something that can be checked. The next one waits for the user's word.

| | Stage | Done when |
|---|---|---|
| 1 · done | **Service on this PC.** Tables, movements, visits, heat, burning. No game | Tests cover repeated messages, two visits at once, negative balance, a crash in the middle and burning |
| 2 | **Match server.** Its own program, without graphics or sound | Two players enter, rob, sell and leave, with processor and memory measured |
| 3 | **Money and police file online.** Practice keeps the files of today | Editing the files of the PC changes nothing online |
| 4 | **Trust, shelf and house**, then the newspaper ranking | The menu shows the same on two computers |
| 5 | **The whole wipe.** Theft at the station, ransom, heat at the wharf, first two themes | One full burn, one lost file and one paid ransom, in the game |
| 6 | **Closed test** with friends on a private network | One week with no lost or duplicated item |
| 7 | **On the internet** | Only with the user's authorisation for publishing and cost |

The street and the raids come after stage 5, on the same service.

## Cost

| Piece | Cost |
|---|---|
| Stages 1 to 6 | Nothing for the service: it runs on this PC |
| Service on the internet | Cloudflare has a [free plan](https://developers.cloudflare.com/d1/platform/pricing/) with 100 000 rows written a day. The [paid plan](https://developers.cloudflare.com/workers/platform/pricing/) starts at 5 USD a month with 50 million a month |
| Machines for the matches | **Unknown, and the largest part.** Depends on how many players one machine takes, measured in stage 2 |

Prices read on 24 December 2026 through a search, to be checked again before paying.

## Risks

- **Engine.** Stages 2 to 6 use the Unreal already on this PC, in its server mode (`Live -CityServer`). Only a packaged server for rented machines needs [Unreal built from source](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-dedicated-servers-in-unreal-engine), in stage 7. There are 347 GB free on E:.
- **Performance.** The city was only tried with players hosting. 24 players on one server were never measured.
- **Cheating in a match** (aim, seeing through walls) is another subject. This plan protects progress only.
- **Losing the PC.** The credential is tied to Windows. The recovery code exists and must be offered before progress matters.

## Decided

Accepted by the user with the order to start, on 24 December 2026:

1. **Rooms hosted by players do not count for online progress.** Without this, anyone can create money.
2. **Everybody starts online from zero.** The files of today can be edited, so importing them would bring false money. They stay for practice.

## Stages 2 to 5 · What exists in the game

**Never run in Unreal.** Written while the game must stay closed.

```powershell
.\Tools\Pryors.ps1 Live -CityServer -Online
.\Tools\Pryors.ps1 Live -Base -Online
```

The first starts the city with online progress. It creates the key of this server the first time. The second opens the game showing the online progress. `-Menu -Online` does the same for the main menu. Without `-Online` everything is as before. A guild service that was already running must be restarted once, or it does not know the new requests.

| File | What it does |
|---|---|
| [PryorsProgress](../Source/Pryors/Online/PryorsProgress.cpp) | Only on the match server. Opens the visit, reports what happened, keeps unsent messages in `Saved/MatchQueue`, one folder for each server key, and follows the stolen files |
| [PryorsOnline](../Source/Pryors/Core/PryorsOnline.h) | On the player's computer. Chooses between practice and online, and never mixes them |
| [PryorsPoliceFile](../Source/Pryors/UI/PryorsPoliceFile.cpp) | The page of the menu: the file, the theme of a new one and both sides of the ransom |
| [PryorsHeatRules](../Source/Pryors/Online/PryorsHeatRules.h) | Share of the wharf, the same as the service. `python Tests/progress_rules.py` compares the two |

- On a match server the profile only comes from the service. What the player's computer sends is ignored.
- The equipment travels as the same text as the practice vault, without the credits.
- Practice files are not read or written during online play. A copy of the last online file and trust stays in `*-online-v1.txt`, only to show.
- The basement plantation does not work online yet: its shop refuses to buy.
- A ransom can only be paid from the menu, never during a match.
- **Cities always online**, decided on 25 December 2026. With `-PryorsOnline` the menu map enters the cities only on a server (the Marina is on [standby](Future/Marina/README.md)), always as a thief, and practice stays in the TestZone. **Without that flag the map enters alone, as before**: turn it on for everybody only when a server is open to the public, because without one the cities cannot be entered.
- The Pipas map checks each visible online city with authenticated `POST /v1/cities/status` using the city and client version. The result gives the current player count and capacity of the automatic choice. It never gives an address or holds a seat. Only confirmation calls `/v1/cities/join`, which checks eligibility again. A missing status response leaves local destinations available and lets the player try joining. Offline play skips the query.
- A match server started with `-PryorsAddress=<IPv4:port>` tells the service every 15 seconds that its city is open (`POST /v1/match/city`). After 50 seconds of silence it is closed. The map asks for a place (`POST /v1/cities/join`) and gets the fullest server of the same version with one. An open visit goes back to its own server. Rules in [cities.js](../Services/Guilds/src/cities.js).
- A place is held only until the server counts again. The last word is of the match server, which refuses when full, and the map says so. The squad does not travel together yet through the map.
- For tests, a city server started with `-TestStationPass` gives a police pass to whoever has a file waiting. It does not exist in the shipping build.
- When the service refuses what one player sent, only that player leaves the online match. The rest is sent again.

**The stolen file, today**

1. With the 24 charges, the page that burns the file first asks which object stays.
2. In the city, the [police archive](../Assets/Environments/Interiors/RecordsCabinet/README.md) in the evidence room of the Police Station opens only for whoever has a file there. Holding the key 1.5 s puts it in the backpack and counts as a robbery of the station.
3. The owner takes it to the dock and it goes to the basement.
4. A fall leaves it with the rest of the loot. Whoever picks it up has it, and leaving the city with it keeps it for 24 hours. A police officer who gets it hands it in and is paid.
5. An arrest, or leaving with one's own file, returns it to the station. So does the end of the loot it was in: what a fallen player drops lasts two minutes. The file sticks out of the dropped bag, with the portrait and the name of its owner.
6. Back on the page, the file burns. The next one waits for its theme.
7. Whoever left the city with somebody else's file writes the note on the same page. The owner sees it there, pays and gets the file in the basement. **Tab** changes between the player's own file and the ones being held.

**Chosen while writing, open to change:** the dock as the place where the file is safe.

The [marks on the name](Wipe.md#marks-on-the-name) and [Ksum's calls](Identity/Menu.md#phone--ksum) about the share of the wharf and the file are written too. Which calls were already heard is kept on the player's computer.

## Stage 1 · What exists

Rules in [progress.js](../Services/Guilds/src/progress.js), tables in [progress.sql](../Services/Guilds/src/progress.sql), inside the [guild service](Guilds.md). The guild rules did not change. The tables are added the next time the service starts.

```powershell
node --test Services/Guilds/test/progress.test.mjs
node Services/Guilds/local/match-key.mjs city-1
```

The second command creates the key of a match server in `Saved/GuildService`. Add `--revoke` to cancel it.

| Request | Who | What |
|---|---|---|
| `POST /v1/match/visits` | Match server | Opens a visit with the player's proof of identity |
| `POST /v1/match/save` | Match server | What happened and what players carry, for up to 32 players at once |
| `GET /v1/progress` | Player | Own profile and the files being held |
| `POST /v1/progress/plan` | Player | Object to keep, before the theft |
| `POST /v1/progress/burn` | Player | Burns the file that is in the basement |
| `POST /v1/progress/theme` | Player | Theme of the new file, once |
| `POST /v1/progress/weapon` | Player | Buy, research, upgrade, pack or store a firearm against the current profile revision |
| `POST /v1/progress/move` | Player | Items between backpack, house and safe |
| `POST /v1/progress/ransom`, `/ransom/pay` | Player | Asks and pays the ransom |
| `POST /v1/progress/ransom/seen` | Player | The holder saw the money of the ransoms, up to payment `last`. One that arrives meanwhile stays |

**Example values, for testing:** ransom up to 25% of the owner's credits and half of it leaves the game, 5 000 credits for handing a file to the police, 30 minutes on the ground, visit over after 10 minutes without a save.

**Choices made while writing, open to change:**
- The share of the wharf applies only to the part of a sale inside each step, like a tax. Passing a step never makes a player lose money.
- A paid ransom puts the file straight in the owner's basement, ready to burn.
- The 24 hours count from the first loss, even if the file changes hands.

**Linked saves.** Players who exchanged items go in the same save. Retry an unanswered save with the same number.

On a permitted departure from Porto, only valuables already placed in the home backpack enter the service's `carried` snapshot. The crossing pays nothing. At the next admission, put the goods back into play once and keep any overflow and unrelated service items in the profile. A normal disconnect cannot extract fresh field loot. A dock sale consumes the quoted goods and preserves the online weapons and their loaded rounds. Seizure, death and local play retain their separate rules.

Run `python -B Tools/RunTest.py -n 3 -- Tests/progress_visit.py --transfer` for a disposable Porto match. The editor fixture drives the server inventory operations with two connected players, checks the linked save, and compares the dock receipt and both profiles after reconnecting. The unsold case starts at the home storage boundary after a permitted crossing. Test bridge geometry separately.

Every request of the player gets the whole profile back.

**Online armoury.** The profile returns a weapon revision, thirteen research stages (0 unseen, 1 acquired, 2 Enhanced, 3 Masterwork), two sold-out flags in LB-6 and G-200 order, and a list of physical weapons. Entries carry the design, level, loaded rounds and whether the copy travels into the city. The position in this list identifies a copy only within that revision. The service validates each order against that revision outside an active visit. Refresh after a conflict or a lost response. Never replay a purchase with a fresh revision automatically.

The server prices each step using the [economy](Economy.md#weapon-research) and checks stock against its own UTC day. Burning a file clears equipment and research while retaining the two purchase dates. Practice inventories never migrate. The two online lockers hold 30 weapons together and each firearm uses two cells of the current backpack. Only an authenticated match server replaces the carried list, excluding personal samples and starting weapons. Keep the stored list unchanged during a visit. When the visit closes, store additional loot where possible and keep overflow in the backpack. Empty snapshots record losses. Missing snapshots from older queued messages leave the list alone.

Update the progress service before starting new match servers. Use `node Tests/online_weapons.mjs` for a disposable HTTP test with real saves, simultaneous orders, prices from the game header and a server restart. Menu orders require a profile less than 45 seconds old and a closed visit. An order receipt must include a readable inventory with a new revision. Refresh an ambiguous result with a read and leave the next purchase to the player.

**Not done:** general backpack and house sizes, reserve ammunition and weapon finishes, house prices and daily copies. The Cloudflare edition was not run.

## Most wanted by cash balance

The online police file shows the first alias from the service's top ten on the existing progress refresh (20 seconds). The JSON field `ranking` contains alias, tag and money. The historical database column `credits` is the wallet in money. There is no conversion or separate currency. Fame, offences, sales totals and temporary police pursuit have no weight.

Only positive balances with a match visit or save in the current UTC calendar quarter qualify. Closing the visit retains its timestamp. Existing closed visits whose timestamps were cleared by older servers qualify on the next visit. Equal balances use stable player ID order. A quarter change clears eligibility without touching accounts. The newspaper reads the same ordered snapshot for the headline and all ten places. A response older than 45 seconds is unavailable. The 20-second refresh only reprints the sheet when the standings change.


### Leader portrait

The match server includes the validated Street packet on the first save with an appearance and on changes. Existing players without a packet get a portrait after their next online visit. Closing a visit and burning a file preserve the last appearance. The service reads the leader and their packet in one ranking query and returns only the leader's packet as `portrait`. The client uses the police mugshot renderer, with no camera feed or player-supplied image. If the packet is missing, the cover still prints the correct alias and balance. A change of appearance alone updates the cover.
