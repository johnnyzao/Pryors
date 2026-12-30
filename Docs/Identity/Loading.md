# Loading pages

Part of [PRYORS identity](README.md).

On 29 December 2026 the player made the loading pages part of the identity of the game and ordered one for every map, following Pipas V4 and Porto V4. A map never opens over a frozen picture, a black screen or the painting of another place.

| Place | Painting | State |
|---|---|---|
| Pipas, on the way in and before its map | [Pipas V4](../../Assets/Interface/Menu/Travel/T_PipasV4.png) | Approved, the reference |
| Porto | [Porto V4](../../Assets/Interface/Menu/Travel/T_PortoV4.png) | Approved, the reference |
| My Base | [Base](../../Assets/Interface/Menu/Travel/T_Base.png) | Approved on 29 December 2026 |
| FFA | [FFA](../../Assets/Interface/Menu/Travel/T_FFA.png) | Approved on 29 December 2026 |
| TestZone | [TestZone](../../Assets/Interface/Menu/Travel/T_TestZone.png) | The Result, approved on 30 December 2026 |
| Menu and basement | [Painted wall](Entry.md) | Approved, stays apart |

The Marina is on standby. It borrows Pipas until it returns with its own painting.

## The painting

- **One place, one moment.** Raven and Hush in the middle of something that belongs to that place: the map on the bonnet, the bag in the boot, the gate closing behind them. Never a pose, a portrait or a postcard.
- **Same hand.** Stylised game-model faces, angular shading, visible brush strokes, hair in solid clumps. Not a photograph, a comic or a render.
- **Same light.** Daylight, strong blue sky with cream clouds, warm sun from the left, cool blue shadow along the bottom.
- **Same people.** Raven with short silver hair and Hush with the brown undercut, both in the Rider outfit. The car is the plain white hatchback.
- **Close and low.** One of them large in the foreground, the other further back, the place readable behind.
- **Real place.** Start from a picture of the map as it is in the game. Weapons point down. No shots and no blood.
- **Bodies and objects that could exist.** Asked by the player. Look at every hand, joint, contact and object enlarged before the painting enters the game: five fingers that really close on what they hold, never a fist resting on the front of it (when the palm is behind a post, only the fingertips and the thumb show, with a free gap for the fingers), limbs of equal length, feet on the ground, doors with hinge and handle, a sliding gate with its track, crates that rest on each other, weapons in one piece.
- **Calm lower fifth**, for the logo, the bar and the tip. Nothing written in the painting: no letters, numbers, brands or interface.
- 16:9, at least 1672 by 941.

## The page

- Bottom left the complete light logo, bottom right what is happening in Grenze Gotisch, under both a thin bone bar and one tip in Barlow.
- The bar fills only when the time left is known. Otherwise a short piece runs from side to side. Never invent a percentage.
- One useful tip about that place, in one or two plain sentences, true in the game today.
- No artificial wait. The page leaves when the map is ready.

## Where it lives

`Source/Pryors/UI/PryorsLoading.cpp` holds the paintings, captions and tips and draws the page. The Pipas map uses the same drawing while it looks for a place. During the load the engine draws it outside the game thread, so everything it shows is prepared before the trip. It covers every trip to a map: the basement, Pipas, the guild and a server. Only the painting in use is in memory.

The first level of a run has no page, because the opening belongs to the painted wall.

To add a place: add its painting to `Assets/Interface/Menu/Travel`, its name to `Tools/Menu/import_travel_art.py`, then its painting, caption, tip and level to `PryorsLoading.cpp` and the translations to `PryorsPortuguese.inl`. Import with:

    UnrealEditor-Cmd.exe <Pryors.uproject> -run=pythonscript -script=<Tools/Menu/import_travel_art.py> -AllowCommandletRendering -unattended -nosplash -NoSound

    python Tests/loading_pages.py

The test fails when a packaged map has no page, painting, tip or translation.
