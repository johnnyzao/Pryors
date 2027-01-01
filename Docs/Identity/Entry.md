# Entry · Painted wall

Part of [PRYORS identity](README.md).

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

The originals are in `Assets/Interface/Menu/Entry`, taken from the approved preview. In the PRYORS root:

    python Tools/Menu/build_entry_wall.py
    UnrealEditor-Cmd.exe <Pryors.uproject> -run=pythonscript -script=<Tools/Menu/import_entry_wall.py> -AllowCommandletRendering -unattended -nosplash -NoSound

    python Tests/entry_wall.py

With `-only=material` added to the command, only the material is redone.

To review without opening the game by hand, start `/Game/Pryors/Maps/Menu -game -UseFixedTimeStep -FPS=60 -PryorsIntroProbe=<folder>`. It saves ten frames per second and closes at the end. With `-PryorsIntroSkip` it rehearses the skip.

The pieces of the previous opening, with the coin, were removed on 26 December 2026.

## Sound

The opening of the [menu music](../../Assets/Interface/Menu/Music/README.md) loops while the game loads. The crowbar strikes on the nearest sixteenth of the guitar: it comes in during 0.42 to 0.62 s and the hold after it takes up the difference, so the opening keeps its length. From the next bar line on, the theme rises over a whole bar while the opening fades.

Three sounds, under the music and over the background of the basement: the lamp (`Cave_Lamp`), the spray can (`Cave_Spray`) and the crowbar on the wall (`Cave_Bar`). The spray follows the real speed of the paint. It closes between two letters and is silent while the loading is stopped. They belong to the **Interface** volume and the originals are in the [sounds of the basement](../../Assets/Interface/Menu/Basement/Audio/README.md).

## First entry

On 29 December 2026 the player retired the police station cinematic and kept the name choice and the complete painted opening. On 31 December the player asked for a real-time remake of the police photograph. The player approved the real-time scene and its immersive Cinema mix on 1 January 2027.

- A new profile starts in the Wardrobe. The name field is on the board. Use 3 to 14 ASCII letters, digits, underscores or hyphens. Backspace erases a character. Enter or a click on Continue confirms a valid name. Escape cannot skip a required name. The painted wall starts after the save succeeds.
- A valid name in `Saved/Booking.ini` goes straight to the painted wall, even if the previous film was interrupted before writing `Done=1`. Keep the older `Ficha.ini` migration. Write `Name` and `Done=1` together for compatibility. The guild and online sign-in continue to use the same name.
- `FPryorsBooking` in `Source/Pryors/UI/PryorsBooking.cpp` owns naming and the real-time scene. The gallery passes control to `StartOpening()` once. The film and its three dedicated assets are archived in `Assets/Interface/Booking/Retired`, outside the runtime content. Pipas still uses its own film and decoder.
- In Development, `-PryorsBookingProbe=<folder>` exercises the name handlers without saving and captures the handover to the painted wall. Add `-PryorsNameClick` for mouse confirmation. `-NoPryorsBooking` skips the name step for existing automation.
- Run `python -B Tools/RunTest.py -n 1 -- Tests/FirstEntry.ps1 -Cinema` for both characters and the three playback phases. Run `python -B Tools/RunTest.py -n 1 -- Tests/FirstEntry.ps1` for the name-only fallback after the Development build. Check the empty, short and full names in English at 16:9 and Portuguese at 21:9, followed by the painted wall. The test uses isolated user folders and checks both confirmation paths. The enabled label must be visible even when the ink textures are still compiling. `Tests/first_entry_pixels.py` compares the contrast of the three captures and checks that the wall appears.

<a id="entrada-prevista"></a>
## Police photographs

On 31 December 2026 the player ordered character creation first. Open the existing Wardrobe on the photographs wall. Continue saves the look and opens the police room with that character. Escape cannot leave the Wardrobe for the menu. If interrupted after Continue, resume at the room with the saved look. If either stage fails to load, use the standard name field. The clock stops at the board until the name is confirmed. Escape goes to the board before confirmation and to the painted opening afterwards. The two portrait targets are temporary. Keep the archived movie out of the game. See [room controls](../../Assets/Interface/Booking/Room/CONTROL.md).

On 1 January 2027 the player chose [room 3](Reference/BookingRoom.png), the riverside intake annex. Keep the rain on the quay window to the left, the Douro and bridge beyond a granite pier, grey plaster and a blue lower wall, the property cage, steel bench, tray and paperwork, wet stone floor and drain. No side door.

For the front photograph use face 2 on [Raven](Reference/BookingRaven.png) and [Hush](Reference/BookingHush.png). The brows draw down and together, the eyes narrow at the lens and the lips press shut. Hold this expression through the exposure. The flinch follows the shutter. Reserve the slight smile for the last look over the shoulder. The board keeps both grips, the whole logo and the identity lettering. The name shot keeps the face above the board in both 16:9 and 21:9.

The [Cinema bank](../../Assets/Shared/Audio/BookingCinema/README.md) starts with the room. At seven seconds the ambience loops while the player types. Confirmation starts the second half exactly once. Escape skips to the board or ends the scene after signing. The painted wall retains its own cues.

## Earlier studies

On 29 December 2026 the player requested all five proposals in motion and authorised reuse of the retired player's controls only. The [local comparison](../../output/entry-five/FirstEntry.html) contains five silent studies with Raven and Hush in Beginner. It has no police station footage, soundtrack or captions. The comparison is for staging and timing, separate from the game.

The five studies cover the missing tool, the last banknote, the passenger, the shop window reflection and the first call. None has been selected. A selected scene must use the current Raven or Hush appearance in real time in Unreal. Keep the name choice and painted wall in the game.
