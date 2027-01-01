# Pipas drive-in

On 26 December 2026 the player selected Miradouro and the 48-second silent film. The player approved the activities, then removed voice selection along with every parking speaker. Popcorn is the only recreational interaction. The film is on the physical drive-in screen. The entrance sign stays separate.

## Counter

Use the counter to speak to [Mei](Identity/Reference/Mei.png). Choose with the mouse or the arrow keys and press Enter. Escape returns one level. The counter never starts a private mission. The shoe activity has been removed.

The player tested and approved the three sample offers and their menus in game on 28 December 2026. The practice market charges the protected pouch. These prices do not change other shops or resale values.

| Supply | Requirement | One-time fee | Unit price |
|---|---|---:|---:|
| Armor plate | Available immediately | 0 | 100 |
| ORVEX | None | 250 | 200 |
| ADREX | Unlock ORVEX | 500 | 250 |

Unlocking and buying require separate confirmations. Access survives using or losing an item. A purchase joins existing stacks before taking another space. With a house, storage takes priority over the backpack. Without a house, purchases go straight to the backpack. A refused purchase costs nothing. Safe uses the existing home money transfers. Talk explains payment and collection.

## Betting tables

The player approved the look of the steel tables and the way of joining them on 30 December 2026. Three stand between the arrival and the parked cars: Roulette, Blackjack and the one for the fights. Their places are in `PryorsMatinePlan.h`.

Walk up to a free place and press Use. The camera goes over the paper and Backspace gives it back. No gesture was added. With a stake in play the table answers "Finish this round".

| Table | Time to bet | Limit per spot | Rules |
|---|---:|---:|---|
| Roulette | 20 s, always running | 10 000 | One zero. Pays 35, 17, 11, 8, 5, 2 and 1 to 1 |
| Blackjack | 12 s after the first chip | 10 000 | Six decks, blackjack pays 3 to 2, one split |

The five chips cost 50, 100, 500, 1 000 and 2 500. In the solo yard, purchases draw on the existing local profile in order from backpack, pouch and home credit. They stay in the saved profile (`FBase::Chips`, field 21) until changed back in Exchange. The roulette result is saved when the bets close and a blackjack stake leaves the profile before the first card, so closing the game undoes nothing. A hand left in the middle stands and is paid.

The yard runs alone. The fight table and three rail papers can be opened even then. They show "No fights yet". The tables have no sounds.

Sums are in `PryorsCasinoRules.h`, the bets of the paper in `PryorsBetLayout.h` and the tables in `PryorsBetTables.cpp`. Models are in [Tables](../Assets/Environments/Pipas/Tables/CONTROL.md). Run `Tests/casino.py`, and in the yard `Pryors.TestBetTables` with a `-UserDir` of its own and `-BetShots=<output directory>`.

## Fight ring

The player chose the ring of lorry tyres and chain on 30 December 2026 and approved its [hill setting](../Assets/Environments/Pipas/Hill/CONTROL.md) on 1 January 2027. The only Pipas ring sits in the hollow at (62.4, −9.15, −1.6) metres in yard coordinates. The fighters approach from the yard under the gallery. The tyres and drums stop players. Nothing grows inside. The former site at (32.5, 9) is ordinary yard ground. The three tables and the fight paper at the tables stay in place.

`APryorsBout` is both the ring and the fight. The lobby places one in the yard and the TestZone one on the [outer west apron](TestZone.md) at (-17000, -2800) cm from the TestZone origin. At the table end of the sand, Use with empty hands joins or leaves the queue. The first pair has 20 s to enter. One signup gets the same deadline when a walk-in arrives. Leaving a call does not reset the other person's deadline. A no-show loses the turn. Civilian profiles cannot fight. Two walk-ins can start directly with an empty queue. When the pair forms, the server reserves the sand, moves other people to separate walkable positions clear of bodies and solids, cancels if none is free and opens betting for 20 s with spectators nearby. Without spectators the wait stays 3 s. A three-second count follows with bets closed. The fight remains best of three rounds of 60 s, breath, guard, and a loss for whoever leaves for 3 s. Nobody loses health, armor or equipment. The rules and their numbers are in `PryorsBoutRules.h`.

The yard has one player until the lobby is shared, so for now fights happen only in the TestZone.

| Check | Command |
|---|---|
| Rules | `python Tests/bout.py` |
| Two players and a server | `Tests/BoutNet.ps1` |
| Ring in the yard, with pictures | `Pryors.TestRing` with `-RingShots=<output directory>` and a `-UserDir` of its own |

The model is in [Ring](../Assets/Environments/Pipas/Ring/CONTROL.md).

### Raised stand and fight book

In Pipas three flights lead to a bridge and a 12-place gallery at +2.4 m. Two links descend to the 24-place U at +0.8 m. Both outer stairs reach the hollow, with a second route to the yard from the south foot. The three papers sit at +1.8 m. The two levels share a fight and a book with the table in the yard. The flat [TestZone stand](../Assets/Environments/Pipas/Stand/CONTROL.md) retains its own mesh, collision and west plot. Both maps use the same bout code.

Use opens the paper. Select a chip and click one half once. Tab opens Exchange. Backspace leaves without withdrawing the stake. Each side starts with 500 from the house. The displayed player stakes exclude those floats. Current odds include them and the 5 percent cut. The final pool decides payment. A winning bet returns at least its stake. The server checks the fight number, window, position, fighter, room team, squad, guild, balance and one of the five chip values. Before accepting another bet the book checks that every possible prize fits, allowing for chip purchases before settlement. Withdrawals remain available over the buying ceiling. Cash out all includes any change below 50.

#### Practice money

Standalone uses the existing local profile for Exchange. The network TestZone does not load that profile or the online city wallet. Never import client balances or pay a network result into a private save. Instead the server keeps separate practice chips and exchanged notes in Saved/SaveGames/FightBank-v1. Accounts start empty. In a network TestZone with admin access, use K > Economy > Money to put banknotes in the backpack. Use the stand paper and press Tab for Exchange. No trip to the cargo safe is needed. The balance shows the amount available to buy in one order, rounded down to a multiple of 50 and capped at 50000 and the remaining wallet limit. A purchase spends saved practice notes first, then backpack notes, then secured cargo cash (SafeCash). The pouch is excluded.

The server checks the current inventory for each order and prepares a copy of the backpack. It saves the complete wallet change before applying the prepared backpack and safe changes in the same game thread call. A failed write leaves all three balances untouched. A sale returns banknotes to the backpack. If the entire sale does not fit, the paper reports that the notes remain in the practice account. If that account cannot take the entire sale either, the chips stay put. The server records each successful exchange revision. Only a request at the current revision can move funds. Backpack sales carry a receipt in the same file. It is not spendable credit. Buying back chips reduces that receipt. The next save caps it at the cash still carried. On departure, the server takes back the remaining sale proceeds and credits them to the practice account. On server restart the lost inventory is replaced by account credit for the outstanding receipt. Ordinary loose notes and SafeCash still follow the TestZone session lifetime. A cargo deposit that would overflow the safe is refused in full. No transfers to other servers. A future shared lobby must provide its own authenticated wallet binding before sharing currency.

- The server binds a signed social ID if available on the first visit. Guests use their private random Stand-*.ticket scoped to the server address and port under SaveGames. Keep the same profile and server save directory. A missing guest ticket cannot recover a previous account. This is a practice identity, unsuitable for a public economy. An expired proof blocks payment requests. A changed identity requires reconnecting. The server checks both fighters again at bet time.
- The server writes the chip debit and refundable hold together in a flushed replacement file before accepting. A failed write refuses the bet. The single writer holds an exclusive lock. Clients only receive their own balance and the common odds.
- Leaving the paper, quitting or losing a bettor connection does not cancel a bet. Settlement writes every account in one replacement, clears holds and includes disconnected players. A failed settlement blocks new books and retries. The next visit reads the saved balance.
- Leaving before the count cancels the book. An active fighter forfeits under the ring rules. If both fighters are gone before the decision, the server refunds everyone. A tied round repeats. **Open for player review**. Three consecutive drawn rounds currently end without a winner and refund the stakes. An intervening scored round resets that count. A medical kit cannot be started or consumed in the ring.
- On shutdown the ring checks the actual terminal result, even before the next tick. Before announcing a winner it flushes a replacement with the outcome, fight number, predecessor checksum and exact final balances. If replacement fails, payment stays pending. Reopening completes a valid matching temporary result before handling unfinished stakes. With no durable result, unfinished holds are refunded once. If storage cannot write even the temporary result, the server cannot preserve a decision across a crash. A committed result has no holds to refund. Invalid or repeated account keys stop loading. The original remains in place and the server attempts a diagnostic .rejected copy. The checksum cannot detect manual restoration of an older valid file.
- No new audio. Possible future contacts are steps on the steel treads and boards, chips landing, the closing bell and the payout. These require separate approval.

Run Tests/BoutNet.ps1 through RunTest with three slots for the original test or four slots and -Book for the listen server, two fighters and two bettors. Use isolated user directories. The latter uses a TestZone room and the K money request for 10000 in each backpack, plus 250 in each safe. It tests partial and whole exchange, rapid requests, insufficient funds, a full backpack and disconnection after the reply. It uses deterministic hits and checks the account file. It restarts the departing client with the same ticket, checks a rejected stale exchange, injects a payment failure after flush and opens the actual ledger twice to check each owner. It does not replace the ordinary punching test.

On 31 December 2026 the original dedicated server and two clients passed the punching, guard, rounds and health restoration checks. The four-player run rejected the fighter and a late order from an existing bettor. An extra player was moved out. Two opposite stakes of 500 returned in full after cancellation. Reopening the pending copy twice also left both at 1000. The second fight ended 2-0 with one bettor disconnected. The saved accounts held 1450 and 500, leaving 50 for the house. The fighters stayed at zero. No fifth client or process crash was tested.

On 1 January 2027 the revised four-player TestZone run checked 20500 in starting funds. The server refused the fighter, a room teammate, a changed identity and a late first wager. The ejected guest walked on the client and the server. Both fighters left the first fight and the hold returned. In the next fight each bettor sold 50 after betting 500. One backpack was full. The other player received the notes, disconnected and came back with 50 in the account. A delayed duplicate was refused. The probe interrupted file replacement after flushing the final result and opened the ledger twice. By owner there were 10650 chips plus 50 notes for the winner, 9700 chips plus 50 notes for the loser, zero holds, zero outstanding deliveries and 50 for the house. Both fighters stayed at zero. The test simulates replacement failure without crashing the process. Use Tests/BoutNet.ps1 -CheckBookLogs with the run directory to verify saved logs without starting Unreal.

The corrected stand passed the full route in both directions at walking and running speeds. The fixed TestZone plot, yard tables, lobby safety and perimeter probes passed. Shots in `output/pipas-apostas/shots/` include the west approach, clear bays and plan. The same yard camera averaged 20.68 ms per frame with the stand visible and 21.19 ms hidden in one short run. A pre-change build was not timed. These samples do not establish a performance improvement. Before the route correction both halves of LobbyCar passed the bay checks but failed the admin catalogue assertion and could not reach waypoint 0. Its target (14, 3) lies on the roulette table at (14, 2.6). The drives stopped before testing the route past the stand. The K catalogue must include vehicles in Pipas under the player's all-maps decision. Ordinary delivery remains restricted. The money change kept the previous filter. The independent all-maps update removed it.

LobbyCar now requires a drivable vehicle in the K catalogue. The first two targets are (14, 7.5) and (22.5, 7.5). Both halves passed this section and the stand at 30 Hz on 1 January. On the first combined route the selected car continued to the map after hitting a parked car at (4.5, 20.4) towards point 10. The neighbour moved 234 cm, which failed the unchanged threshold of less than 1 cm. This was in the parking aisle, well beyond the stand. The yard team moved the two aisle entry points to (1, 13.7) and (4.6, 16.9). Both garage halves then passed in the shared build at 30 and 60 Hz. All 26 drive records showed zero stops and 0.0 cm of parked car movement. The long drive opened the map after 187 m at 30 Hz and 188 m at 60 Hz.

## Yard

The only car machine is beside the snack bar. Requests go through the lobby mode, which reserves one of 24 parking bays and checks occupancy. The car stays put if occupied. A full yard refuses the request. When returning from the map, the driver first tries the saved position, then a nearby clear space and then a free bay. If none fits, the driver returns on foot. The car remains outside until recalled.

The peaceful rule applies to the lobby. Walking or driving beyond any edge opens the flat map. M opens it inside the yard. Escape closes it. The basement keeps its own map.

The shaped terrain supplies one continuous contact surface across the yard, hill and both roads. Cars stop at the pedestrian area from X = 30 m and Y ≤ 13 m. The minimap and remaining distance follow the outside polygon in `zone.json`. Crossing the former join stays inside. A return on foot checks the saved floor and clearance, so a walk below the gallery stays on that level. Falling through the terrain triggers rescue.

Test the perimeter with Pryors.TestLobbyRim and -LobbyRimShots=<output directory>. Pryors.TestHill runs the pedestrian circuit, papers and rail jumps. Use -HillViews and -HillShots=<output directory> for cameras and timings. Add -PipasHillBaseline only for the paired Development reference run. Pryors.TestLobbyCar accepts -HillCars for approaches and reversing or -EdgeRoutes for crossings. Run Pryors.TestYardGames with -PipasMediaTest and a private -UserDir under output to verify popcorn and the absence of recording.

## Projection

The two silent prints in Content/Movies each contain 864 frames at 18 fps, 1024 by 448. Only the selected language plays. The media player is local to the yard. The material masks the three missing panels of the 12 by 6 screen. BACK SOON is visible until playback starts or if the print is absent. The disabled-film switch is -NoPipasFilm.

Rebuild both prints with Python, Pillow and imageio-ffmpeg. Pass an untitled PNG master numbered 0000 through 0863 and a fresh output directory to Tools/pipas_film.py. It reads the English title frames from PryorsFilm.h and their translations from PryorsPortuguese.inl. Check the prints before copying them to Content/Movies. Tools/pipas_film_material.py rebuilds M_PipasFilm in Unreal with commandlet rendering enabled.

## Regression checks

Run Tests/languages.py, Tests/flat_map.py and Tests/matine.py. Use the shared RunTest queue for all native runs. Start Development on /Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsLobbyMode with rendering enabled. Keep per-run logs, user data and captures under output/.

- Pryors.TestLobbySafe checks arrival height, the trigger and server gates, a positive control with the same gun, throwables, damage, four exits on foot and at the wheel, and an occupied return point. Run in real time so Slate and gameplay progress together.
- Pryors.TestLobbyCar checks the machine, occupancy and driving. Use -LobbyCarLaps=0 and -LobbyCarLaps=1 for the two halves of the garage.
- -PipasFilmProbe=<absolute output directory> saves five native frames and exits after observing the loop. Repeat with -PryorsLanguage=en and -PryorsLanguage=pt. Check panel cutouts, titles, the loop log and the disabled-film fallback.

## Development validation on 26 December 2026

Module SHA-256 `55143D421C2E24D1C08E0A423ED8ED5CFB685872AA733CD6303DA041EA050019`.

- The rendered PT lobby safety run passed in `output/pipas-safe-20261226-164437`. The English projection loop and screen mask were checked in `output/pipas-film-en-20261226-164354`. The final Portuguese print also looped in `output/pipas-film-pt-20261226-163923` before the last foliage and road adjustment.
- The two simultaneous GPU driving runs were stopped under heavy load. The final NullRHI run in `output/pipas-headless-20261226-164353` passed all 12 vehicles and the 24 occupied bays including refusal of the next request. Multiplayer clients were not tested.
- The final untitled frames are in `output/pipas-final/master`. Four replacement shots use native captures of Hush, the Mulligan on the track, the firefight and Raven's portraits in the opening and burning file. The English and Portuguese prints total 11,051,591 bytes.
- A camera teleport during a heavily loaded run showed a view under the ground. Normal arrival stayed above ground in the final checks. The cost of the projection in isolation has not been measured.

## Follow-up verification on 26 December 2026

A driver selecting a city from the Pipas map keeps the vehicle model, paint and skin and takes the driver's seat at the destination. Walking and cancelling are separate paths. The local Development run with Pryors.TestLobbyTravel passed in Porto/Gaia with model 18, coat 1 and skin 4 in a clear bay (output/pipas-trip-20261226-172659). This test ticks the map each frame. It does not check remote server booking.

- The ten perimeter frames in output/pipas-rim-20261226-171859 show the continuous verges and both access roads. The previous black strips came from mesh scale and axis conversion.
- The garage and parking probes passed in output/pipas-garage-20261226-170643 and output/pipas-headless-20261226-170552. Driving out opened the map.
- The activity probe in output/pipas-yard-20261226-171922 checked the synthetic take byte for byte and saved the portrait to the isolated test profile. The menu run with -GalleryTest -PipasWallTest -PipasMediaTest loaded that portrait on the basement wall (output/pipas-wall-20261226-172310). The separate full gallery test stopped earlier at Collection step 16.

## Locker, table and verge regression

The film-can storage owns the controller keys while open. Escape, Menu, Use and Inventory close it before the yard or settings can consume the same press. Restore look, movement, cursor and loadout together. Pryors.TestLobbySafe exercises the three default exits and the four yard boundaries on foot and in a car. Use -LobbyMapShots=<output directory> for the map captures.

The flat map uses a clean still of the real basement table. To rebuild, run the Menu level at 1920x1080 with -GalleryTest -BakePipasMap -GalleryShots=<output directory>. Keep PipasTable.png in Assets/Environments/Pipas. The capture excludes the lamp and labels. The interactive layer owns both, keeps live destination data and uses the projected pin coordinates in a centred 1280x720 frame. Recheck the pins after any camera or table change.

The perimeter probe includes four steep downward views of the corners. The rectangular driving colliders stay invisible beneath the continuous terrain. The valley uses non-volumetric atmospheric perspective past 65 metres. The fourteen frames in output/pipas-rim-20261226-174539 and the controller results in output/pipas-locker-20261226-174748 passed in Development. Geometry counts and unpackaged asset sizes are not frame-time measurements.

### Miradouro rim verification, 2026-12-26

Development passed LOBBY_RIM across 14 views and LOBBY_CAR for the garage, bays and map entry by car. The revised crest stays outside the playable area. The bridge remains visible. Distant scenery still uses the fixed atlas. No isolated GPU timing was recorded.
