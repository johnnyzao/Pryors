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

Chips cost what they say, in notes of the protected pouch: 50, 100, 500, 1 000 and 2 500. They stay in the saved profile (`FBase::Chips`, field 21) until changed back in Exchange. The roulette result is saved when the bets close and a blackjack stake leaves the profile before the first card, so closing the game undoes nothing. A hand left in the middle stands and is paid.

The yard still runs alone, so there are no other people at the tables and the money only moves in practice. The fight table has nothing to bet on until two people can meet in the yard. It shows "No fights yet". The tables have no sounds.

Sums are in `PryorsCasinoRules.h`, the bets of the paper in `PryorsBetLayout.h` and the tables in `PryorsBetTables.cpp`. Models are in [Tables](../Assets/Environments/Pipas/Tables/CONTROL.md). Run `Tests/casino.py`, and in the yard `Pryors.TestBetTables` with a `-UserDir` of its own and `-BetShots=<output directory>`.

## Fight ring

The player chose the ring of lorry tyres and chain and approved its look on 30 December 2026. It stands to the right of the cars, with one way in towards the tables (`Ring` in `PryorsMatinePlan.h`). The tyres and drums stop players. Nothing grows inside.

`APryorsBout` is both the ring and the fight. The lobby places one in the yard and the TestZone one beside its entrance. Two people with free hands who stay inside for 3 s start a fight: best of three rounds of 60 s, breath, guard, and a loss for whoever leaves for 3 s. Nobody loses health, armor or equipment. The rules and their numbers are in `PryorsBoutRules.h`.

The yard has one player until the lobby is shared, so for now fights happen only in the TestZone.

| Check | Command |
|---|---|
| Rules | `python Tests/bout.py` |
| Two players and a server | `Tests/BoutNet.ps1` |
| Ring in the yard, with pictures | `Pryors.TestRing` with `-RingShots=<output directory>` and a `-UserDir` of its own |

The model is in [Ring](../Assets/Environments/Pipas/Ring/CONTROL.md).

## Yard

The only car machine is beside the snack bar. Requests go through the lobby mode, which reserves one of 24 parking bays and checks occupancy. The car stays put if occupied. A full yard refuses the request. When returning from the map, the driver first tries the saved position, then a nearby clear space and then a free bay. If none fits, the driver returns on foot. The car remains outside until recalled.

The peaceful rule applies to the lobby. Walking or driving beyond any edge opens the flat map. M opens it inside the yard. Escape closes it. The basement keeps its own map.

The parking area uses a continuous ground surface without per-bay overlays. The shoulder and roads use the bounds-checked Valley imports. Test the perimeter with Pryors.TestLobbyRim and -LobbyRimShots=<output directory>. Run Pryors.TestYardGames with -PipasMediaTest and a private -UserDir under output to verify popcorn and the absence of recording.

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
