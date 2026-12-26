# Entry · Painted wall

Approved by the player on 26 December 2026, with the percentage, in [PRYORS entry 01](../../.runtime/previews/pryors-entrada-01/index.html). It replaces the coin of 23 December. The spray and the blow were approved in the same study that day. It is written in the game but the player has not seen it there yet.

A lamp comes on over the wall of a cell. The black letters of the approved logo are painted one after the other, and how much is painted is what has loaded. The paint runs. When everything is there, a crowbar comes in, strikes the wall and stays as the leg of the Y. The lamp goes out, and the name travels to the lower left corner of the [menu](Menu.md) and stays there as the title.

- **One picture.** There is no stage, no light and no mesh. The menu panel draws the material `M_EntryCell` over the whole window: wall, paint, marks, number and crowbar are worked out in a single pass, in `Tools/Menu/entry_wall.hlsl`. It passes no exposure and no film curve, so the colours are those of the preview. The dust of the blow is drawn over it.
- **Movement.** `Source/Pryors/UI/PryorsIntro.cpp`, with the numbers of the preview (`percurso.js`, `cena.js` and `app.js`), in fixed steps of 1/240 s. The runs of paint come from the logo itself, in `PryorsIntroPaint.inl`, written by the builder below.
- **Loading.** 45 % are the weapons and charms, 30 % the player's character and 25 % the basement. The brush never passes what has loaded. A slow frame holds the action. A level or a character that is missing counts as loaded, so the entry never waits forever.
- **Smooth.** Strand hair pulls in its simulation in one go, which used to stop the picture, so that is read first, a little per frame, and the character after it. The character, the weapons and the basement are only used once their meshes are ready.
- **Percentage.** Scratched by hand beside ten marks, one for every ten per cent. The number is the lesser of what has loaded and what is painted, and never goes back. 100 comes when the painting is complete, or with the skip. After three seconds without news the lamp breathes slowly.
- **Skipping.** Any key or click goes straight to the menu, as soon as everything has loaded.
- **Name.** Always the whole word in the approved letters. The light one, `T_InkLogo`, starts exactly over the painted one and arrives at `NamePlace()` of `PryorsMenu.h`, where the menu keeps it.

## Changing the pieces

The originals are in `Assets/Interface/Menu/Entry`, taken from the approved preview. In the Pryors root:

    python Tools/Menu/build_entry_wall.py
    UnrealEditor-Cmd.exe <Pryors.uproject> -run=pythonscript -script=<Tools/Menu/import_entry_wall.py> -AllowCommandletRendering -unattended -nosplash -NoSound

    python Tests/entry_wall.py

With `-only=material` added to the command, only the material is redone.

To review without opening the game by hand, start `/Game/Pryors/Maps/Menu -game -UseFixedTimeStep -FPS=60 -PryorsIntroProbe=<folder>`. It saves ten frames per second and closes at the end. With `-PryorsIntroSkip` it rehearses the skip.

The pieces of the coin (`SM_Entry*`, `T_EntryCoin*`, `T_EntryName`, `T_EntryPaint`, `T_EntryRoom`, `T_EntrySteelORM`, the other `M_Entry*`, `Cave_Roll`, `Cave_Coin` and their builders) are no longer used by the opening. They stay in the project until the player decides.

## Sound

The opening of the [menu music](../../Assets/Interface/Menu/Music/README.md) loops while the game loads. The crowbar strikes on the nearest sixteenth of the guitar: it comes in during 0.42 to 0.62 s and the hold after it takes up the difference, so the opening keeps its length. From the next bar line on, the theme rises over a whole bar while the opening fades.

Three sounds, under the music and over the background of the basement: the lamp (`Cave_Lamp`), the spray can (`Cave_Spray`) and the crowbar on the wall (`Cave_Bar`). The spray follows the real speed of the paint. It closes between two letters and is silent while the loading is stopped. They belong to the **Interface** volume and the originals are in the [sounds of the basement](../../Assets/Interface/Menu/Basement/Audio/README.md).

## Booking · first entry

On the first entry of a profile, before the opening, the **Booking at the police station** cinematic runs, approved by the player on 18 December 2026 in the [preview](../../.runtime/previews/pryors-ficha-01/index.html) with music 2. The exit shot passes directly to the opening, which is the loading screen. The final stamp of the study was removed.

- The film is rendered in Blender (Cycles), with the body animated in Clay Graph, and plays from `Content/Movies/Booking.mp4` with the Electra plugin. The code is in `Source/Pryors/UI/PryorsBooking.cpp`.
- The name is engraved on the board. `Booking.mp4` has the film at the top and, at the bottom, the coordinate pass of the name box, rendered in Blender with the same camera, blur, *motion blur* and lens distortion. The `M_BookingFilm` material reads the name in `RT_BookingName` at those coordinates, pixel by pixel, and paints it with the light of the board. This way the name moves with the board and stays behind the fingers.
- The scripts are in `Tools/Booking/`. To redo the film, run `stmap.py` on the scene's `ficha.blend`, which stays local only because it uses the Humanoit character, and then `assemble_film.py`: the frames are generated in Python and the encoding is done in Blender. Recreate the assets with `booking_material.py` (`UnrealEditor-Cmd … -run=pythonscript -AllowCommandletRendering`). The video is 1280×1200: the film at the top and six 426×240 panels at the bottom (coarse u, v, coverage, two triangle waves in quadrature and a reference grey for sRGB).
- The game draws the subtitles, the room's booking sheet and the flash on top.
- The film stops at the board until the name meets the nametag rule (3 to 10 letters, numbers, `_` or `-`). The name is stored in `Saved/Booking.ini` and becomes the suggested name on the Guild page. With `Done=1`, the cinematic does not appear again. Esc skips to the name and, after signing, to the end.
- The sounds are in `Assets/Interface/Booking/Audio`, with ElevenLabs credits. They are imported with `UnrealEditor-Cmd.exe <Pryors.uproject> -run=pythonscript -script=<Tools/Booking/import_booking.py> -unattended` and sit in the **Interface** volume.
- To review without changing the profile, start `/Game/Pryors/Maps/Menu -game -PryorsBookingProbe=<pasta>`. It saves two captures per second, signs «Barqueiro», shows the transition to the opening and closes the game. `-PryorsBooking` forces the cinematic and `-NoPryorsBooking` skips it.

<a id="entrada-prevista"></a>
## Planned entry

**Specification of 19 December 2026, pending integration.** The Booking described above remains the reference in the root until the route changes.

Without a valid name, the route opens the Wardrobe. Create a civilian, choose the mask and use **Choose name**. Type 3 to 10 characters (letters, digits, `_` or `-`). You can go back to the look before confirming with **Create character**. The first option serves as the default, including in old looks. You can change the choice in the editor. The mask is part of the look, takes up no space and cannot be bought, lost or looted. The server decides whether it is worn on each visit to Bahia.

The [planned arrival](../Future/Prompt-Arrival-Cinematic.md) uses the character created in a scene of 20 to 30 seconds in real time in Unreal. You can skip it. It ends in the [Southgate lobby](../OpenBay.md#percurso-previsto), without going through the menu. Ksum Nole hands over the Bica in the first conversation. In later sessions, the main game starts at the house, if you have already bought it, or in the lobby.

**State of the integration.** In the version being integrated, a valid name skips the creation and the Booking is reserved for explicit review. The final cinematic has a separate delivery. The provisional lobby transition can be skipped with Esc or Space and respects the arrival-already-seen flag. The alternative arrival study stays outside the game. The mask field in the look is independent of that swap. The street characters and masks covered by the Humanoit licence stay out of the Windows package while the restriction is in force.
