# Match HUD

> Read [PRYORS identity](README.md) first. This page says how the HUD is built.

**Kill feed audience.** At knock and elimination time the server sends one reliable notification per player within 150 m horizontally of the victim, including the boundary. The attacker, victim and credited assistant always receive it. Height is ignored. For a delayed elimination use the victim's current position. Run `python Tools/RunTest.py -n 4 -- Tests/DamageNet.ps1 -FeedRadius` for the three-client boundary and participant regression.

**Life events.** Show a figure on hands and knees for a knock. A death shows a skull, replacing the matching knock if still visible. Match the victim and knock time so separate lives remain distinct. A completed revival scores the previous life silently and adds no event to the feed. A subsequent knock starts a new entry.

**Kill feed - Outline 01.** The player chose proposal 01 from the five kill feed studies. Keep the four latest eliminations at the upper right, newest first, with no background, gradient or end stripe. At 1600 x 900 use a 32-unit right margin, top 26, 30-unit rows and 4-unit gaps. Barlow Condensed Bold names are 19, helpers 17 and guild tags 15. Use 22-unit monochrome emblems, white weapon silhouettes, warm white effects and white headshots. Thief, police and civilian use #FF7973, #A5D2FF and white. Black outlines and shadows follow only the glyphs. Entry takes 120 ms and the last 300 ms of the 3.89 s lifetime fade out. Capture the reference events in Development with `python Tools/RunTest.py -n 1 -- Tests/HUD.ps1 -City -KillFeed -Width 1920 -Height 1080 -CaptureDirectory outline-check`.

**Minimap column · 21 December 2026.** Approved by the player as proposal 04 · Coluna of the study in `.runtime/previews/pryors-minimapa-01`.

- **Shape.** One rectangle of 246 × 146 at x 32 and y 28, on the 1600 × 900 scale. It has the margin and the width of the health bar, and the 3-unit corner of the hotbar. The positions are in `MiniColumn` (`PryorsHUDViews.h`).
- **City minimap.** Porto shares the [Paper II](Reference/PaperII.png) chart and site symbols with **M**. Keep the bone paper, pale streets, dark buildings and bridge. Leave text, filters and hover details on the large map. Hide overlapping sites and respect the same profile restrictions. Marina keeps its own chart.
- **Controls.** The minimap starts visible with locations on, 450 m across (150–800 m), 100% size (75–150%) and 90% chart opacity (20–100%). Keep the character centred by default. With centring off, show more ground ahead. Choose fixed north or rotate the chart with the character. The arrow follows the body independently of the camera. Pipas and the block keep their fixed plans and support visibility, size and opacity.
- **Paper II in Porto.** Scroll to zoom at the cursor and drag to pan. The centre control follows the player back to their position. All, Sites, Exits and Squares filter the same view. Hover for distance, status, tools and alarm. Mark with the usual ping controls or a click, repeat to clear. The six gates use their actual crossing lines. Missions stay accessible from the upper left. Keep the live game visible around the sheet. Plate and icon sources are in `Assets/Interface/HUD/PaperMap`.
- **Signals.** White arrow for the player, white diamond for the objective (held at the edge when it is outside the window), lime for allies.
- **City · Focus (05).** Show only an active objective with one white diamond and its distance under the minimap. Keep free exploration clear, with the nearest loot suggestion on the full map only. Keep the balance and pocket count off the match HUD.

**Knocked · Linha · 23 December 2026.** Chosen by the player as proposal 1 of five, studied in the browser. It replaces the dark band in the centre. On the 1600 × 900 scale, 77 units under the crosshair: **KNOCKED** on the left and the seconds left on the right, over a bar of 340 × 8 in orange. Under it, the use key with **Use syringe** (or **Wait for your squad** without one) and Space with **Give up**, both with the paint stroke of a held key. The seconds blink in the last 8. During a revive or an injection the bleeding is paused, so the bar goes pale. The keys leave during any timed action and Orbit shows its progress. The code is `PryorsPrompt::Knocked`.

**Performance line · 23 December 2026.** The first look, a dark plate over the minimap, was rejected by the player the same day: only small letters, no plate, against the very top edge in the top right corner. This look was accepted by the player the same day. **Settings → Graphics → HUD and camera → Performance** has Off (default), FPS and Detailed. One line of 11 units with a thin dark edge on the letters. Detailed adds the 1% low of the last 1000 frames, the frame, game, render and GPU times and, in someone else's match, the ping and the packet loss. It updates twice per second, also shows in the menus and, when off, has no widget. The code is in `Source/Pryors/UI/PryorsPerformance.cpp`.

**Vehicles, 31 December 2026.** Leave the area above the hotbar clear in every seat. No speed dial, number, unit, vehicle name, passenger label or integrity bar, including when inventory is open. Read damage on the vehicle itself. Keep cargo and open trunk notices, repair feedback, seat selection, timed effects and the rest of the HUD in place. Engine smoke is the warning. It starts light but visible at 45, builds continuously through 21 and becomes distinctly heavier at 20. See [Vehicle smoke](../DamageByZone.md#vehicle-smoke).

**Grenade hotbar column · Coluna Compacta · 26 December 2026.** Chosen by the player as proposal 02 of five from the grenade hotbar study (`output/grenade-hotbar-study`). When the player carries more than one grenade type in the backpack or pouch, thin micro-pips sit above the closed grenade hotbar slot. Entering the grenade slot raises the remaining owned grenade types upward in compact 44 × 44 translucent charcoal boxes (`#171514` at 46% opacity, 3-unit corners, 3-unit gap, icons at 74% opacity, count `×N` at 12-unit `Barlow Condensed Bold`) topped by a subtle scroll chevron, while the equipped grenade keeps its full 52 × 52 active slot with the `#C9E35B` lime outline. Scrolling (`PreviousItem` / `NextItem`) cycles directly through the owned grenade types and swaps the selected type into the active hotbar slot on the server. The code is in `Source/Pryors/UI/PryorsFieldInventoryUI.cpp`, `PryorsFieldInventoryInput.cpp` and `Source/Pryors/Gameplay/PryorsFieldInventory.cpp`.

## Captions and actions

- **Captions and notices.** They follow [Captions at the object](#captions-at-the-object--03) and have no band. Timed actions and confirmations follow the two rules after it.

### Captions at the object · 03

Approved by the player on 21 December 2026. Use `Source/Pryors/UI/PryorsPrompt.h` in the match.

- **Keys in ink · 26 December 2026.** Chosen by the player as proposal 1, Tinta, of three (`.runtime/previews/pryors-teclas-01`). A key is a dab of bone paint that runs, with its letter in ink. A held key has a stroke of paint under it. When the action is not possible, the key fades and shows a dash. `PryorsKeyArt` draws every key, in the match and in the menus: do not draw a key box by hand. `Tools/build_key_art.py` paints its texture and `Tools/import_key_art.py` imports it.
- `Action` draws the key and what it does on the object. A stroke under the key and the seconds mean that it is held. If the object is outside the view, the caption sits under the crosshair.
- Do not caption what is already obvious: the trunk, loot, furniture that is already open and the stations of the base have no text. Fire and gas only tint the screen.
- The field inventory has no notice strip. For 0.55 s, accepted moves highlight the receiving item in lime. Refusals shake the source outline in orange and show a cross. Tooltips wait until the feedback ends. Closing the inventory clears these signals. Check with `Tests/field_inventory.py --slot-feedback`.
- `Notice` draws the server message. `CityNotice(Message,true)` marks an action that was refused: a rust cross and bone text in the place of the caption. Everything else goes under the compass, with the next step on the second line. The look follows [Notices](../Rules/Interface.md#notices--traço).
- Do not announce a success that the player can already see. Do not go back to bands in the centre or at the bottom.

### Confirmations · 02 Tide

Use `Source/Pryors/UI/PryorsTide.h` in all confirm or cancel dialogs. The approved reference is the deletion of 120 rounds of ammunition in an earlier preview (Shipyard 07, already withdrawn). Darken the scenery, without a blue box. Show the question, the icon and the quantity when applicable and the data needed for the decision. Preserve the costs, the balance, the hold duration and the real shortcuts.

Use `Centered`, `Heading` and `Action` for the composition. Share `FLayout::Button` between drawing and click. The operation stays in the screen's controller. Do not create a new confirmation where the action is direct.

### Actions with progress · 01 Orbit

- **Compact ink interaction bar (03 · Traço Curto) · 2 January 2027.** Approved by the player from `output/orbit-bar-study/index.html` (proposal 03). Timed interactions in the match that do not belong to a hotbar slot (opening furniture/caches, lockers, records cabinet, collecting loose cash/loot with the label **Collecting**, reviving, being revived, injecting while knocked, taking the bag, boarding, selling) use `PryorsOrbit::Draw` right below the crosshair (`CY + 64`, or `Height * 5/6` while knocked): compact `138 × 5` dry-ink stroke (`T_InkStroke`) over a tight Ink bed, Bone/white fill (Coral for giving up), sentence-case action label in Grenze Gotisch Bold (`16.5`) and remaining seconds (`%.1fs`) in Barlow Condensed Bold (`13.5`) with Ink outlines and no background plate. Looking away from a cache, locker or records cabinet being opened keeps the bar active while the opening remains in reach on the server.
- **Vehicle exit HD ring · 2 January 2027.** Leaving a vehicle (`Leave`) keeps `PryorsOrbit::DrawRing` around the crosshair (`CX, CY`) at the exact original thin dimensions (`R = 13.5`, `HalfStroke = 1.15`, `Pad = 0.75`) rendered in HD with 128 segments and sub-pixel feathered anti-aliasing. Register the action in `Progress` of `PryorsHUD.cpp` with the start and the end on the player's clock. In UI panels (such as the basement bench), keep `PryorsOrbit::Draw` next to the action. Do not draw a background band. **Collecting · 30 December 2026:** the bar makes one full pass for each object, full as the hand gets there and the object leaves, then starts again (`ReachRing`). Approved in the game.

- **Weapon reload in the hotbar (04 · Raridade Vertical) · 1 January 2027.** Approved by the player from `output/hotbar-reload-study/index.html` (proposal 04). While reloading, the active weapon slot fills vertically from bottom to top behind the weapon icon using its rarity colour (`Shade(*I, 0.50f)`), switches the slot outline and key label to the rarity colour, and displays the remaining seconds (`%.1fs`) discreetly at the top of the slot, mirroring the consumable fill. Works on both bound hotbar slots and an unbound equipped weapon slot.
- **Consumables and armor plates in the hotbar · 25 December 2026.** Chosen by the player (Proposal 02 with item rarity colour). Instead of drawing Orbit in the centre, active consumables (`Consuming`, `ConsumeStart`, `ConsumeEnd`) fill their closed hotbar slot vertically from bottom to top behind the icon using the item's rarity colour (`Shade(*I, 0.62f)`) with a matching rarity outline and the remaining seconds (`%.1fs`) discreetly at the top of the slot. A consumable used directly from the backpack or pouch without a hotbar shortcut appears in a temporary 52 × 52 slot to the left of the hotbar with the inventory key underneath. The wait between doses (`Cooldown`) still appears on shortcuts of the consumed kind. Medic kits have no cooldown. An interrupted use briefly lifts the retained icon above its shortcut (or the bag for an unbound item), with no central notice. When taking the bag, omit icon and seconds in Orbit.
- Hide during map, inventory or shop. An interruption removes the indicator immediately. Only after reaching 100% is there a 190 ms pulse. The retraction ends at 250 ms, with no tick and no completion message.
- Persistent values of health, protection and weapon reload stay in their own indicators. Do not confuse waiting time with an action in progress.
- Validate in Unreal with `Tests/field_inventory.py --consumables` and `--delete-items` in separate runs via `Tools/RunTest.py`, with `--capture` in output.

### Admin menu

Approved on 29 December 2026 from the playable preview. **K** opens it over the live world: the player keeps moving and looking, and noclip still answers. A light wash of ink on the left, 45 % at the edge, replaces any panel. The list is 36 from the left, on 1280 by 720: names in Grenze Gotisch, values and keys in Barlow Condensed, and only the chosen row painted in bone. Deleting is painted in danger and asks for a second press.

- **Lists:** Noclip, Go to, Weapons, Equipment, Vehicles, World, Loot, Practice, Economy and Placed. The last three used stay under Recent.
- **Admin access (31 December 2026)** follows the administrator on every playable map, including My Base, raids, Porto/Gaia, the lobby and rooms. K uses the same catalogue for guests and hosts. Weapon levels and trial designs follow the granted copy. Keep personal storage separate. Respect physical limits, missing world targets and saved online progress.
- **Economy (31 December 2026)** has one row, Money. Left and right select 10 000, 25 000, 100 000, 250 000, 500 000 or Fill the backpack. Enter adds banknotes in stacks of up to 25 000 and reports the amount that fit. The server checks the request. Saved online matches refuse it. The Store and its simulated Pry have no entries in K, Recent or search.
- **Keys:** up and down choose, left and right change the value of the row, Enter uses it, Backspace goes back, Tab changes section, F searches everything in both languages, K or Escape closes. The menu opens again where it was.
- **Editor:** an object, a piece or a car shows a see-through bone preview on the ground under the centre dot before Enter drops it. In noclip, or from Placed, choose a placed object with the left button: G moves, R turns 15 degrees, C copies, Delete removes and Escape lets go. The wheel turns what is held and otherwise changes the noclip speed: 5, 20, 60, 130 and 250 m/s.
- **Match HUD:** hidden while the menu is open or during noclip.

The code is in `UI/PryorsAdminMenu.cpp` (catalogue and actions), `PryorsAdminTree.cpp` (lists and keys), `PryorsAdminEditor.cpp` and `PryorsAdminPanel.cpp`. An entry nobody placed in a list still appears at the end of its section.

### Shops

All the pages are drawn by `PryorsStore`. Each owner fills in an `FPage` with the cards and keeps its own purchase rules. The **arrows** and the wheel move through the grid, **Tab** changes section, **Enter** confirms. In the TestZone, clicking a card confirms straight away. In the Tide House the card only selects, because it spends real credits.

The photographs come from `PryorsStudio`. The game places the real model in a set of its own, with the same lights, lens and background, and photographs it when the card appears for the first time. It keeps the 72 most recent. A new item with a model does not need an image. If the model is missing, the card shows "No photo" and the game log writes `PRYORS_PHOTO missing`. The Tide House pieces are imported with `Tools/import_equipment.py`. `PRYORS_EQUIPAMENTO=Faltam` imports only the ones that do not exist yet.

## Layout

- **The scene in the foreground.** Leave the centre free for the action. Use text directly over the image, with a soft shadow so it can be read both in the garage and in the sun. Reserve the larger surfaces for lookups.
- **Orientation.** Place the objective and the distance in the top left corner, the compass in the centre and the lighthouse next to the place name under the objective, with the pockets below it. The top right corner is reserved for the killfeed. Show the clock when the activity justifies it. The destination marker is gold.
- **Player state.** At the bottom left, combine the health value with a thin line. Each weapon shows the ammunition inside its own card, in first and third person. The reload fills the active weapon hotbar slot vertically from bottom to top in the weapon's rarity colour with remaining seconds at the top. While carrying the bag, the delivery gesture takes priority. In admin sessions, **Admin** in white follows the name above the health bar. The TestZone and the city draw no strip with shortcuts. The keys are in **Settings → Keys**.
- **Typeface and colour.** Use the [typography](Typography.md) with the [match signal colours](README.md#colour). Distinguish the main value from the caption by size and weight.
- **Map, scoreboard and settings.** Keep the scene visible at the margins, with a translucent background and a clear hierarchy of titles, values and selection. In the demonstration, try **M**, **Tab** and **Esc**.

## Crosshair

The [original crosshair](Crosshair.md) is the dot when not aiming and the smaller point when aiming down the weapon's sight. Each player can edit their own in **Settings → Crosshair**.

## Proximity voice

Hold **V** to talk. **Z** throws the bag. You can change both in **Settings → Keys**. The game preserves custom shortcuts. The icon appears next to your name or in the teammate's orbit when there is audio above the voice threshold. Pressing in silence keeps the icon hidden.

The server only sends the voice to players less than 25 metres away, including teammates. The volume holds up to 3 metres and decreases linearly to silence at 25 metres. When you release the key, open the text chat, lose focus or change team, the game stops the capture. The test `python -B Tests/voice.py --render` uses three local players in the TestZone and synthetic audio, without depending on microphones or headphones.

## Lower bars · 13 December 2026

On the left, each ally has a name, a colour dot, health and respawn status. The cross identifies the player's health. The group shows how many are active. The shield appears during respawn protection and coffee marks the temporary movement bonus. Eye (03) appears once beside the local health number when wanted and disappears when clear. The eye opens wider at 10 points, when other players can see the Most Wanted position on the city map.

On the right, the name and the ammunition share the footer of the card. In the compact slots, the count has priority over the name. If the equipped weapon loses its shortcut, its card stays visible next to the backpack. The field inventory presents two wide slots and three compact ones. The backpack shows the occupied cells in the 24-cell personal grid. The line next to the city zone still indicates the commercial capacity. The first number of the counter is the bullets in the magazine and the second is the ones you have in the backpack for that weapon. Each weapon keeps its own bullets.

## Hits and eliminations

The particles and the halo of Hits 03 surround the crosshair in a reference diameter of 6° at 84° of horizontal field. Six warm dots mark the head and four cool ones the body. The Ubuntu digits show the health taken in the match. In Dock 07, **N** activates the mannequin and the examples of 48 and 24.

The local damage confirmation uses [Direto 11 · body 01](../../Assets/Interface/HUD/Feedback11/Direct11_body_01.wav) at 0.88 and [Cinema 10 · head 01](../../Assets/Interface/HUD/Feedback11/Cinema10_head_01.wav) at 1.05. Each event confirmed by the server plays once in 2D, with the zone given by the server and without distance attenuation. It respects the confirmation option and the impact volume. The spatial impact continues for the other players and for whoever landed the hit if they turn the confirmation off. On eliminations, Laura 1 comes in 78 ms later.

To check in Unreal in standalone mode, open `/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1` with `-game -PryorsHitDistanceProbe -PryorsAudioProbeVolume=100 -PryorsAudioProbe=<pasta-absoluta>`. The trial uses bots 6 and 7 at 3 and 65 metres, first body and then head. It repeats the four contacts with shot audio. In the Bay, the same test compares the body with the confirmation on and off.

Each elimination confirmed by the server counts once for the player who got it. The streak restarts on respawning or when more than five seconds pass between eliminations. A hit without an elimination does not extend the window. Dock 07 simulates an elimination on a head contact and restarts the streak when the practice is reset.

The voice and the skull advance through **Elimination → Double Kill → Multi Kill → Ultra Kill → Fantastic → Unbelievable**. From the sixth onwards the same recording and animation repeat, while the counter keeps going up. The previous voice fades out in 25 ms when another starts. The 75 ms pause affects only the animation.

The interpretation approved on 14/12/2026 is [Laura 1](../../Assets/Interface/HUD/Series13/Source/ElevenLabs/Laura-1.mp3). The game loads the six lines from `/Game/Pryors/Audio/Laura1`. To record the sequence in Unreal in development, open Menu with `-game -PryorsWardrobe -PryorsAudioProbe=<pasta-absoluta> -PryorsAudioProbeSeries` and sound on. The test session records PryorsAudioProbe.wav and ends. The `-PryorsFirstKill` option only swaps the opening of the practice for "First Kill".

[Originals and reproduction](../../Assets/Interface/HUD/Series13/Credits.txt) · [Animation shared by the HUD and Dock 07](../../Source/Pryors/UI/PryorsHitFeedback.h)

## In the city

The small symbols of the HUD and the map are in [Symbols](Icons.md).

The [open Bay](../OpenBay.md) is the official reference for the HUD. The city stays active when someone enters, leaves or extracts. The profile and the activity determine the objectives. The minimap is in the top left corner with the objective below it. At the bottom left, the health of the allies present appears above the player's health, without preset places. **Tab** shows the population by profile. The game's regression tests take place in the TestZone.

The strip in the bottom right corner identifies the selection in cyan. Items without ammunition keep their icon. In the Dock 07 field the ten models of the training catalogue appear in two rows of five. The field arsenal remains independent of the Bay equipment. In the Dock 09 simulation, the strip follows the shop choices in the order of the shortcuts.

When the player loses health, the four edges of the screen turn coral and fade in about 0.65 s. The centre stays clear. The signal also appears with grenade damage.

### Marking a place

In the Bay and in the Dock 09 simulation, press the mouse wheel or **Y** (defaults of **Ping** and **Ping · 2nd key**) to mark the crosshair point. **M** opens the map and frees the cursor. Click with the left button, or use one of the ping keys over the chart. Return with **M** or **Esc**. Both keys are chosen in **Settings → Keys**, including the side mouse buttons. The button chosen earlier in Controls is recovered. In the Dock 07 shooting range, **M** remains reserved for the targets and **Tab** for the inventory.

- Each player can keep one mark for 20 seconds. A new point replaces the previous one. Repeating less than 2.5 m away erases the mark. The server applies a minimum interval of 250 ms.
- The position is fixed. The side arrow shows the direction when the point leaves the frame.
- The server sends the position to the author and to the authorised allies. In the city, police officers share among themselves. Thieves and civilians have personal marks while there are no private groups.
- The scenery and the metrics come from the match. The chart filter is applied when the texture is generated. The Unreal overlay uses shading and transparency. The original HTML demonstration used CSS blur.

### Reproducing in Unreal 5.9

The shared projection is in `PryorsChart.h`, the drawing in `PryorsMatchHUD.cpp` and `PryorsHUDViews.cpp`, the marking in `PryorsPings.cpp` and the keys in `PryorsKeys.cpp`. The Dock 09 chart is imported and its generator left with the old Bay. For the city charts, follow [Two city maps](../OpenBay.md#dois-mapas-de-cidade). The imported texture is `Content/Pryors/Art/HUD/DefaultChart.uasset`.

Compile PryorsEditor Win64 DebugGame. Run `Tests/HUD.ps1 -DebugGame -City -CaptureDirectory Bruma/Baia -Width 1600 -Height 900` to capture the reference HUD. Run `python -B Tests/haze_pings.py` for the local network trial, with `--engine` if the installation is on another disk. For the ten Dock 07 slots, use `Tests/Gallery.ps1 -DebugGame -Range -FixedStep -Fps 30 -Width 1600 -Height 900 -CaptureDirectory Bruma/Arsenal`. Each capture opens in the viewer through its own address.

## Visual sound effects

24 December 2026. The option in Settings, Audio, Accessibility has four positions (`ESoundStyle` in `PryorsSettings.h`). It is off by default. Only sounds that other players can hear appear.

- **Crosshair.** The soft arc around the crosshair, with the icon in the middle of the line.
- **Compass.** Hotbar boxes under the compass, at the bearing of the sound. The line fills as the sound gets closer. Sounds from behind wait at the shorter end, two per side. Messages under the compass move down while this style is on.
- **Icons.** The icon and an arrow, larger when the sound is close.

Vehicle range, 25 December 2026. All three styles use absolute speed for moving cars and motorcycles. The icon appears inside 30 m plus 0.25 m per km/h, capped at 60 m. This gives 35 m at 20 km/h and 50 m at 80 km/h. A visible icon keeps updating for an extra 2 m, still capped at 60 m, then fades over 0.32 s at its last reported position. Throttle changes alone cannot trigger the icon. The local player's own vehicle remains hidden.

Standing footsteps still use two thirds of the audio range (8 m below 450 cm/s, 12 m from 450 cm/s). Crouched steps stay hidden. The cutoff is exclusive. Audio and one-shot cues keep their original ranges.

The icons are always white, in the style of the empty hotbar slots. Coloured icons were refused because they distract. Only the line and the arrow use orange for shots and red for explosions. `Tools/build_sound_icons.py` makes the strip from the cutouts in `Assets/Interface/HUD/Sound`. The study is in `.runtime/previews/pryors-surdez-02`.

## Inventory and fitting room

The [Wardrobe](../../Assets/Characters/Models/Street/README.md) opens from the menu and shows only the street characters. The sections and options are on the left, with the character on the right.

The [shared HUD base](../../Source/Pryors/UI/PryorsPaper.h) brings together the palette, the typography and the drawing of the inventory and Wardrobe controls.
