## Direction

The look, colours, lettering and words of every page come from [PRYORS identity](../Identity/README.md). Read it before this page. The rules below say how to build it.

## Interface research

Apply [pryors-ui](../../.agents/skills/pryors-ui/SKILL.md) automatically for UI work. Check approved local decisions first. For every open UI question, consult both Game UI Database and OpenGame GUI under the [Studio lookup](Studio.md#referências-externas). This includes menus, inventory, HUD, maps, icons and transitions. Routine fixes and reuse of settled patterns need no external search.

## Menu interface

- The main menu follows the approved [Basement](../../Docs/Identity/Menu.md): the live scene behind and text rows with no plates. Settings is an electrical panel on its wall, with General, Graphics, Controls, Audio, Keys and Crosshair, and the same panel opens in a match. The pages that have not changed yet keep `PryorsDrumMenu`.
- The title is **PRYORS**, under the [name and brand rules](../../AGENTS.md#name-and-brand). Keep it on its own, with no slogans, subtitles or secondary phrases. Avoid repeating the selection in cards or labels and never simulate status data. Keep necessary instructions, warnings and action feedback.

## Key prompts · Tinta

Mandatory for every key shown in the game, now and in the future. The player approved it on 26 December 2026.

- Draw every key with `PryorsKeyArt::Key`, on the match canvas and in Slate menus alike. Never draw a box, plate, frame or bare letter of its own for a key.
- A key is a dab of bone paint with its letter in ink. Pass `bHeld` when the key is held, so the stroke appears under it. A key that does nothing now fades and shows a dash.
- The caption is bone text beside the key, on the object, with no band behind it. The rest of the prompt follows [Captions at the object](../Identity/HUD.md).
- Change the look only in `PryorsKeyArt` and `Tools/build_key_art.py`, so that every key changes together. The numbers of the hotbar slots and the keys painted on the settings panel are part of those drawings and stay as they are.

## Pages on paper · Pincelada

The player approved it on 26 December 2026 for the settings panel, the guild cabinet and the store case.

- On paper, one pass of black paint covers what is chosen and its letters turn to bone. On black tape and tabs, the paint is bone and the letters are ink. Draw it with `PryorsInk::EMark::Brush`, never with a yellow box or frame.
- Titles, names and buttons use `EFace::Name`, with only the first letter as a capital. Settings, amounts and small text use `EFace::Label`. `PryorsInk::Calm` lowers the texts of the table that are written in capitals, but never the names of players.
- Keys on paper are inverted: the pieces of `PryorsKeyArt::Slices` in ink and the letter in bone. Red is only for loss and errors.
- The objects stay as approved: the electrical panel, the key cabinet and the hard case. Only what is written and drawn on them follows this rule.

## Inventory and city shops · Lettering

The inventory in the match and the city shops keep their layout, colours, prices and numbers, chosen on 26 December 2026. Only their titles, object names, tabs, buttons and key captions use Grenze Gotisch, with the first letter as a capital. No ink on these pages, and the hotbar stays as it is.

### Field inventory weapon tooltip · Ruled A

The approved weapon card uses a horizontal rarity gradient, thin row dividers and a white body damage curve. Use Grenze Gotisch Bold for the weapon name, attribute labels, graph caption, pellet qualifier and magazine caption. Use Barlow Medium for the description and Barlow Condensed Bold for values, units and axis labels. Show the loaded count and capacity separately from any item price. Read damage and cadence from the combat profiles, including the per-target pellet cap.

## Notices · Traço

Mandatory for every loose notice over the game or the basement, now and in the future. The player approved it on 26 December 2026.

- Draw every notice with `PryorsNotice::Show`, on the match canvas and in Slate menus alike, or with `PryorsNotice::Banner` where there is no HUD. Never give a notice a band, box, plate, colour or lettering of its own.
- From the server and from gameplay code, send `CityNotice(Message)` for an event, `CityNotice(Message,true)` for a refusal and `CityNotice(Message,false,true)` for danger. `PryorsPrompt::Notice` puts each one in its place.
- **Event:** bone letters under the compass, for 3.5 s. **Refusal:** the same letters at the object, after a rust cross. **Danger**, only for a loss, an alarm or a failure: a rust stroke of paint under the first line, for 6 s. Rust never colours the letters.
- The lettering is Grenze Gotisch, with only the first letter as a capital. It is chosen in `PryorsNotice::Face` and nowhere else. The captions beside the keys keep theirs.
- Say what happened in two to four words. The next step goes after " / ", on its own line. Send nothing for what is already seen or heard, and when something is missing before an action, let the caption show the dead key and say what is missing.
- Messages inside a page, such as the feedback of a shop or of the inventory, belong to the design of that page.

## Internal icons · Haze

- For the small symbols of the match HUD and the map, use the [Haze icons](../../Docs/Identity/Icons.md) by default. Their colours do not carry over to menus or item icons. Reuse the five approved drawings for the trunk, the vehicle, the ferry, the lighthouse and the compass. The **Cobalt** variant is the main one for the HUD and the map. The **Salt** variant is meant for light backgrounds.
- For new internal icons, follow the same language of line, rounded corners and orientation accents. Keep the SVGs in the family `Assets/Interface/HUD/HazeIcons/` and check legibility at 16, 24 and 32 px. On the map, keep a dark protection behind the light glyphs.

## 2D icons of items, weapons and inventory

- **Inventory V3, approved on 22 December 2026.** Apply [the V3 source artwork and shadow recipe](../../Assets/Interface/Inventory/V3/README.md) to every new or revised item icon across inventory, hotbar, shops and Admin. This includes weapons, ammunition, utilities, equipment, consumables, loot and mission items. Preserve the actual model silhouette, colour, labels and attachments. Keep weapon icons horizontal at their original size and position. Draw single-cell items at 80% in the field inventory grid. Let larger items use more of their footprint and align elongated artwork with the lower-left to upper-right diagonal. Keep Painkillers upright and the remaining items diagonal. Keep a clearly visible black contour, dense contact shadow and soft downward shadow on every new icon. Use the fixed V3 recipe regardless of drawing size. Weapons and the syringe retain their lighter fixed profile. Use charcoal inventory and hotbar backgrounds with rarity fading in to 20% opacity at the bottom. Keep selection independent from rarity. V3 supersedes older icon recipes. Keep the existing rarity system.
- **Look and cut-out:** semi-realistic 2D illustration/painting with a crisp dark outline, tactile materials with subtle wear and immediate legibility at 64 px (with tactical symbols/stencils when they help distinguish the type of item, as on the grenades). Generate the 2D concept on a solid dark background `#18181B` (with no baked shadow, UI text or frame) and cut it out to a transparent PNG with no dark fringe through the same pipeline as `build_weapon_cards.py`. When the item also has a 3D mesh in Tripo, use that same 2D concept in **Image-to-3D** so that the icon and the model in the hand match.
- **Colour backgrounds and cards (approved variant `Sombra`):**
  - **Items with rarity** (weapons and equivalents): generate the cards in the approved variant **`Sombra`** with the official palette and order (`Comum < Incomum < Rara < Épica < Covert < Lendária` — contained gradient, cast shadow and thin rule at the base; Legendary changes only the colour, with no halo or glowing frame).
  - **Items without rarity** (ammunition, grenades, consumables, equipment): deliver the **transparent PNG cut-out** (for slots where the inventory or the hotbar draw their own background) and the **neutral square card `Sombra`** (for the `K` Menu and loot cards).
  - **No numbers in the PNG:** never bake quantities, stacks or ammunition into the image; the numbers are drawn in code on top of the icon.
  - Never leave provisional procedural icons or raw 3D renders that clash with the illustrated family of the inventory.

## Admin inventory and folder names

- **Mandatory item rule:** whenever a new item, weapon, utility, equipment/shop piece, vehicle or playable object is created, it must automatically be visible and spawnable/equippable in the **Admin menu** inside **My Base** (`K`, implemented in `Source/Pryors/UI/PryorsAdminMenu.cpp`). Register the new item in its canonical table (`Shipyard::Designs`, `Caldeira`, `PryorsTrade`, `PryorsFleet::Catalog`) or as an asset under `/Game/Pryors/` — if you introduce a new family of items that does not go through those registries, also connect it to `FPryorsAdminMenu::RefreshCatalog()` and `FPryorsAdminMenu::Execute()` in the same piece of work, without the user having to ask.
- **Folder names in the code:** all folders in `Source/Pryors/` must use English names (e.g. `Equipment`, `Modes/Simulation`, `Modes/Gallery`, `Vehicles`, `Characters`). The project and the files keep the technical name `Pryors` until the planned code rename.
- **Game language:** English is the main language and European Portuguese is the second. Write in English, in the code, every text the player sees and add the translation in `Source/Pryors/Core/PryorsPortuguese.inl` in the same piece of work. Draw them through the existing text helpers, which already translate with `PryorsText::Show`, or call that function at a new drawing point. For signs in the scenery use `PryorsText::Sign`. Keep the internal identifiers. At the end run `python Tests/languages.py`. The approved names are in the [inventory](../../Docs/English-Inventory.md) and the title of the game is **PRYORS**. Pryors stays as the name of the city.

## Base HUD

Follow [Orbit and Tide](../Identity/HUD.md) for all timed actions and all confirmation pop-ups. Reuse `PryorsOrbit.h` for progress and `PryorsTide.h` for confirmations. Preserve the data, the keys and the server authority of each action.
