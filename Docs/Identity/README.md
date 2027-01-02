# PRYORS identity

This is the only page that says what PRYORS looks, reads and sounds like. Read it before making or judging anything a player will see, read or hear. It gives the direction and the closed decisions. The linked pages give the measurements and the method.

**Which source wins:** the player's latest words, then this page, then the page of the area, then any older document, study or image. If two of them disagree, do not choose the older one and do not mix them. Follow the order and correct the page that was wrong.

## The game in one minute

PRYORS joins *pry*, the crowbar, and *priors*, a criminal record. You are a small-time criminal who starts with little, steals, loses and comes back.

- **Criminal, raw and real.** Never friendly, cute, toy-like, heroic or corporate.
- **Real objects first.** A menu is a thing in the basement: an electrical panel, a key cabinet, a hard case, a map on a table. Progress is a phone call, a police file or a shelf of trophies, never a level bar or a progress board.
- **Quiet.** Show only what is needed. If the player can already see it, do not write it.
- **Used, not ruined.** Things have wear with a cause. A home is lived in and messy, never a palace.
- **Light to run.** Few triangles, detail in the textures. Even the highest setting must stay light.
- **Sober colour.** White, grey, black, steel, wood and muted tones. Vivid colour is a signal or belongs to a real object.

| | |
|---|---|
| ![The PRYORS logo on a cell wall](../../Assets/Interface/Brand/Wall.png) | ![Main menu and Collection in ink and bone](Reference/menu.jpg) |
| The brand: black paint that runs, steel crowbar | Ink menus over a real place |
| ![Settings on an electrical panel](Reference/paper.jpg) | ![Keys painted in bone](Reference/keys.jpg) |
| Paint covers what is chosen | Every key in the game |
| ![The dark basement](Reference/basement.jpg) | ![The first house](Reference/home.jpg) |
| The basement: dark, never brightened | The first house: poor, messy, real |
| ![A sober car skin](Reference/car-skin.jpg) | ![An item icon](Reference/item.jpg) |
| Car skin: simple, white and muted (Timberline, on the Auroch Koloss) | Item: a real thing, few big parts, black outline |

## Brand

- The game is **PRYORS**. It is the only name of the game, in titles, documents, objects and skins.
- The brand is always the approved picture, `LogoLight.png` or `LogoDark.png`. Never type it in a font, redraw it or generate new letters.
- Inside the game use the **whole word**. The Y alone is only for the program icon, the installer and Discord.
- Do not add the brand where nobody asked for it.
- **Names on papers, closed 28 December 2026.** The player approved LIBERTY at the top of the 100 note, PRYORS Police on the police stamp, file and records cabinet, The PRYORS Post on the newspaper, and PRYU 274016 on the container plate. On the stamp, the file and the newspaper, PRYORS is `LogoDark.png`. The city is Porto. Ribeira is the north bank, Gaia the south bank. The Douro runs beneath Ponte Luís I.
- Files and uses: [brand](../../Assets/Interface/Brand/README.md). Opening: [painted wall](Entry.md).

## Colour

There are two sets. Do not mix them and do not add a third.

**Ink**, for menus, pages, keys and notices. In code: `PryorsInk`.

| Role | Hex |
|---|---|
| Ink, background and letters on bone | `#0F0D0C` |
| Wet, paint nobody chose | `#1B1816` |
| Bone, text and choice | `#E2DCD0` |
| Steel, secondary text | `#A39F96` |
| Danger, only loss and errors | `#C24A38` |
| Rust, only the cross and the stroke of a notice, never its letters | `#DE5C44` |

**Match signals**, for the HUD during play. They exist to be read in a fight, not to decorate.

| Meaning | Hex |
|---|---|
| Text, health, focus, choice, objective and progress | `#FFFFFF` |
| Armour plates and shield | `#4AD8E8` |
| Critical health | `#FF6B3D` |
| Allies and the active slot | `#B8F25A` |
| Small secondary data | `#A8BDD0` |

**No yellow or gold in the interface.** This covers the ring for leaving a car and every other timed action, the objective, focus, selected tabs, buttons, prices and circles on the ground. They are white, or bone on ink pages. What is not chosen gets dimmer, so the choice still reads. Yellow stays only where it is a real light or object, a rarity, or a colour the player picks. `python Tests/interface_colour.py` finds new cases.

Use only these two sets. A screen that does not match them has not been redrawn yet. Leave it until it gets an approved design and never copy its look.

## Ink

- Whatever is chosen gets **painted**. On dark pages the paint is bone with ink letters, and it may run. On paper, one dry black stroke covers the choice and its letters turn to bone.
- Paint marks a choice, a key or a danger. It is not a texture to spread over everything.
- On the match HUD ink must be **subtle**: keys and notices, nothing more. The hotbar has none.
- Never use a coloured box, a glowing frame, a rounded card or a gradient button to show a choice.
- Use the shared drawings: `PryorsInk` for marks, `PryorsKeyArt` for every key, `PryorsNotice` for every notice. Rules in [Interface](../Rules/Interface.md).

## Lettering

| Use | Typeface |
|---|---|
| Titles, names, buttons and notices of the pages in the new design | Grenze Gotisch Bold, only the first letter as a capital |
| Numbers, prices, ammunition, small labels and key captions | Barlow Condensed Bold |
| Sentences and help | Barlow Medium |
| Only what the police typed | Courier Prime Bold |

Never set small text or numbers in Grenze Gotisch, and never a whole word of it in capitals. Pages without a new design keep their letters. Details in [Typography](Typography.md).

## Words

- **English is the default.** Voices, sounds, pictures, words painted in textures and names use English. The European Portuguese option only translates the text the game writes, such as menus, captions, signs and film titles. Never Brazilian Portuguese.
- **Porto place names.** Keep real Portuguese street, square, stairway and bridge names in Portuguese in both languages. The street layout may differ from the real city. This exception does not extend to fictional names, voices or other text.
- **Porto 23 · Estádio do Dragão, 29 December 2026.** The player preferred the broader, rounder stadium to the long oval. Keep the paired white roof arches and the two levels of seating. The player approved the number and panel in [gate 01](Reference/PortoStadiumGate01.png). Preserve the raised light digits, dark panel, proportions and position above the entrance across gates 01 to 04. Light the entrances and interior. The stadium is a playable destination with a route through the concourse.
- Write every new text in English and add its translation in the same piece of work.
- Say it in two to four plain words. No slogans, subtitles, jokes or sales language.
- Do not announce what the player already sees or hears. Do not invent status, numbers or data.
- Say what is missing, not only that it failed: "You need the terminal".
- Real brands stay out. Cars and weapons have their own approved names. New car names must not look Portuguese.

## Menus and pages

- **First entry, 1 January 2027.** A new player chooses a look in the Wardrobe, enters a name on the board and poses for the police photographs before the [painted wall](Entry.md). A valid saved name goes straight to the wall.

- At the Pipas boundary, show a full-screen loading page before the map, without an advance notice. Check online city availability without holding a seat. The Pipas table allows zoom and pan. Select a destination to inspect its details, then confirm entry separately. Show the loading page again during automatic server selection and travel. Cancelling the map returns to the yard. The basement keeps its single-click map.
- **Loading pages are part of the identity, ordered by the player on 29 December 2026.** Every map opens with its own painting, in the look of the approved [Pipas V4](../../Assets/Interface/Menu/Travel/T_PipasV4.png) and [Porto V4](../../Assets/Interface/Menu/Travel/T_PortoV4.png). The rules, the list of places and how to add one are in [Loading pages](Loading.md). The menu keeps its painted wall. On 30 December 2026 the player approved [The Result](../../Assets/Interface/Menu/Travel/T_TestZone.png) for TestZone. Raven shows her tight group of hits while Hush checks the two holes near the edges of his target.

- One real place, one strong image and very little interface. Panels over a photograph were refused as cheap.
- **PLAY** enters the basement. Wardrobe, Season Pass and Collection are three photographs on the workbench. Settings and Quit stay apart.
- Settings is the electrical panel, the guild is the key cabinet and the store is the hard case. Keep the objects.
- **Custom in-game cursor (1C · Osso Fofo), approved 2 January 2027.** Use a compact, softly rounded tailless pointer in bone (`#E2DCD0`) with a crisp ink (`#0F0D0C`) outline and subtle drop shadow (`Assets/Interface/Cursor/PryorsDefault.svg`), paired with matching bone-and-ink hand and text-beam hardware cursors (`Content/Slate/Cursors/*.cur`). Enabled by default and toggleable in Settings → General (`Custom cursor`) to restore the system cursor.
- **Vehicle cargo, approved 31 December 2026.** Use Trunk and Cargo tabs with separate used and available counts in the existing inventory panel. Open Trunk first. Keep six columns and vary trunk rows by model. One special cargo item uses one independent space. Motorcycles have only the six underseat cells.
- The inventory and the city shops keep their layout and colours. Only the letters changed. Three ink redesigns were refused.
- Home storage, the gate box and similar pages look like the game inventory, not like a big menu page.
- The inventory gestures are the same in every place with the item grid, the seller and the home storage included: the right button opens the card, with Split inside, and Ctrl transfers only with the click held.
- No bar with keys across the whole width of a page.
- Details in [Menu](Menu.md).

## Match HUD

- **Lootable world markers (05 · Nítido + Tático), approved 1 January 2027.** Show a small bone (`#E2DCD0`) diamond with a dark ink (`#0F0D0C`) outline over nearby lootable containers, stocked shelves, market racks and loose valuables within line of sight (up to 7.5 m, 5 m for loose pieces, fading smoothly with distance). When focused within reach, transition the diamond to pure white (`#FFFFFF`) above the `[E]` prompt and contract four sharp tapered diagonal ticks inward around it. Keep dropped backpacks unmarked at a distance, and hide markers on opened containers, empty shelves, decorative scenery, behind cover or smoke, and while menus, maps or inventory are open. Reference: `output/loot-markers-study/index.html`, proposal 05.
- **Weapon reload on the hotbar (04 · Raridade Vertical), approved 1 January 2027.** While reloading the active weapon, fill its closed hotbar slot vertically from bottom to top behind the weapon icon in its rarity colour at 50% opacity, switch the slot outline and key label to the rarity colour, and show the remaining seconds (`%.1fs`) discreetly at the top of the slot, matching the approved consumable fill. Reference: `output/hotbar-reload-study/index.html`, proposal 04.
- **Pickup feed, Edge (02), approved 1 January 2027.** Show confirmed gains to the right of centre, smaller and farther in than in proposal 02 of `output/pickup-stack/index.html`. Use a right-aligned amount or item name in white Barlow Condensed with a soft shadow and the inventory cutout on its right. Keep repeated cash receipts separate. Hold three rows. As a fourth enters from below and the right, lift the stack and fade the oldest above it over 200 ms. Leave the crosshair clear. Opening a container, revealing its contents and moving items within the player's own inventory do not count as pickups.
- **Edge rarity underline (04), approved 1 January 2027.** Underline only ranked pickup labels in the inventory rarity colour. Fade from transparent on the left to full colour at 68% of the fitted label width. Keep the text white and the icon clear. Cash and unranked items retain the plain Edge treatment.
- **Dropped backpack, approved 31 December 2026.** Show a small white bag icon and an outlined MM:SS countdown just above the bag only within opening reach and with a clear view. Leave the bag unmarked at a distance.

- **FFA result, approved 30 December 2026.** Darken the scene and keep the final standings on the right, with the local rank beside them. On the left show the winner and the winning deposit. Only the host gets the Tide restart question. Guests wait. Yes starts a fresh match for everyone in the vendor yard. No returns everyone to the menu.
- **FFA, approved 29 December 2026.** Hold the scoreboard key (Tab by default) for proposal 05 from the FFA study, with the personal rank panel moved to the right of the table and the whole sheet aligned to the right margin as in 02. Show position, player, kills, deaths, K/D, deposited cash and ping. Rank by deposits. Carried cash stays private. M keeps the map.
- **FFA safe, approved 29 December 2026.** Use opens proposal 04. Keep the field inventory on the left and the opening safe with its balance on the right. Use the regular inventory shortcuts, including the item card, split, drag and held fast transfer. Only cash goes in. No withdrawals or automatic deposit on opening.

- **Porto match map, Paper II, approved 28 December 2026.** On M, use the [second sheet](Reference/PaperII.png) from the Paper comparison. Keep the lightly folded bone paper, dark buildings, pale streets, black site silhouettes, dry ink selection, district names and bridge. Reveal street names on zoom and show the tool and alarm on hover. The Porto minimap also uses Paper II, approved 29 December 2026. Keep the player arrow aligned with the character. Default to north up and a 450 m view, with independent distance, size, opacity, rotation, centring, location icons and visibility settings. The travel map stays separate.
- **Vehicles, 31 December 2026.** Drivers and passengers read damage on the vehicle. Keep speed, integrity and the vehicle name off the HUD in every seat. Preserve notices and the position of other controls. See [HUD](HUD.md). Keep the road visible through a natural, progressively denser smoke warning from 45 to 21 integrity. The disabled plume remains distinct at 20.
- **City HUD · Focus (05).** During free exploration, leave the minimap column clear. Show an active task and distance once under the map. No permanent role, location, balance or capacity readouts. Keep the compass, health, armour and hotbar. Reference: `output/hud-five/index.html`, proposal 5.
- **Wanted · Eye (03), approved 28 December 2026.** On the Focus HUD, show one eye beside health when wanted. The eye opens wider for Most Wanted. In Normal, hide it completely. Keep the health number and bars clear. No persistent label, duplicate exclamation mark, stars or progress bar. The reference is proposal 3 in `output/hud-wanted/index.html`. Hide the eye at zero points, show Wanted at 1–9 and open it wider at 10.
- **Glare confirmation** (approved on 27 December 2026). When a flash blinds another player, only the thrower gets one white cutout of the Glare icon at slot 5 (Recorte branco) and one [Fibra sound](../../Assets/Shared/Audio/FlashConfirmation/README.md) per detonation. The cutout fades out by 760 ms. Keep the current item and count visible. If another item has replaced Glare, use its reserve icon or show the cutout above the slot. Fibra follows the blast by 170 ms and respects confirmation sound and impact volume settings. No confirmation on a miss or when only the thrower is blinded.
- The scene comes first and the centre stays free.
- Text sits directly on the image with a soft shadow. No bands, plates or boxes behind it. Slots and the minimap are the exception: grey, translucent, small corners.
- The left column, minimap above and health below, sets the margin. New pieces align to it.
- A caption sits **on the object** with its key. Obvious captions do not exist.
- The hotbar is closed: six slots, white flat silhouettes when empty, effects as small boxes.
- Technical readouts are small bare letters at the edge.
- Basement: only the key captions and the player's Pry balance. Show the same balance on the main menu, aligned with Quit below the performance line. Hide it on all pages. The Store keeps its own balance. Pipas uses the normal match HUD without Pry, and nobody can fire.
- **Opponent visibility, 31 December 2026.** When an opponent is concealed, hide every overhead cue, including the dot, name and Dazed icon. Do not allow marking the opponent through cover, dense smoke, gas, dust or foliage.
- Details in [HUD](HUD.md) and [Nametags](../Nametags.md).

## Icons

- **Items:** a real object that exists, reduced to a few big parts. Painted, crisp black outline, true colours and labels, light wear, soft shadow. No numbers, no frame, no invented gadget, no photographic render. Follow the [V3 recipe](../../Assets/Interface/Inventory/V3/README.md) and read it at 64, 32 and 16 px. Cash uses the engraved drawing approved on 29 December 2026, with the full V3 shadow: loose notes, one bundle, two bundles.
- **Porto landmark loot, 29 December 2026.** The player approved the stadium trophies and match pass, station watch and ticket, market ledger and coffee tin, signed book and binder's stamp, two quay wines, concert master recording and headphones. Keep the forms simple and painted at inventory scale. The two silver cups are separate Mythic items. Engrave 1987 on one and 2004 on the other as part of the metalwork. These dates are physical inscriptions only. One server roll per match has a 1% chance of placing both at the stadium. Each can be collected separately. Neither appears elsewhere.
  The player approved the [19 inventory drawings](Reference/PortoItems.png), including six individual keys and cards. Keep both trophy years readable at inventory scale.
- **Porto keys, approved for Blender on 31 December 2026.** Follow the painted shapes, colour blocks and highlights of the [Porto finds](Reference/PortoItems.png). Keep the red arch and ivory eyelet of [Sé](Reference/PortoKeys/R02.png), the three ribs and angled teal head of [Bolhão](Reference/PortoKeys/B02.png), the gold shell and green oval of [Foz](Reference/PortoKeys/R04.png) and the orange T-grip of [Gaia](Reference/PortoKeys/B08.png). Preserve their blade profiles. The four V3 drawings are the modelling references. The realistic studies were rejected. The player requested integration of the 60 illustrated items and the physical rack in the private base. Use the [V3 inventory originals](../../Assets/Interface/Inventory/V3/Originals) for those items. This does not approve additional Blender designs or the final rack appearance.
- **Porto keys, approved 31 December 2026.** On [Paper II](Reference/PaperII.png), show the destinations of all carried access keys and cards together. Multiple copies of a key share one mark. Remove the access mark when the last copy leaves the inventory. Stored keys can return on a later trip. The physical key rack at home is separate from the guild cabinet. Its appearance is pending.
- **One shadow for every item icon, approved 29 December 2026.** Every icon, now and in the future, carries the same black outline and soft shadow on screen: about 3.5 px around the object in a cell of 70 px. It never grows with the drawing, and no item has a lighter one or goes without. Draw new icons with no shadow and let the [V3 recipe](../../Assets/Interface/Inventory/V3/README.md) add it. `Tests/icon_shadow.py` checks it.
- **Weapon level, approved 29 December 2026 (Riscos).** On the icon the level is only a mark in the top left corner: one white dry stroke for Standard, two for Enhanced, three for Masterwork, for every weapon. Never the word there. The strokes belong to the icon alone: the item card, the armoury, the menus and any other text keep the full name. Do not colour them, the colour belongs to the rarity.
- **Weapon icons follow the thin weapons, approved 1 January 2027.** Every icon keeps its approved painting and direction, fitted part by part to the thin model of its level. The MX7 shows its stock closed, as in the game. A weapon that changes shape changes its icons with it.
- **Interface and map symbols:** simple silhouettes in one colour. Empty slots and the sound icons are flat white, with few wide cuts.
- **Hit marks:** glove for a knock, bullet hole for a kill, shatter for a shield. Closed.
- Approved rarity order and colours for ranked item cards: Uncommon `#67F835`, Epic `#E375FF`, Legendary `#FFB52E`, Mythic `#FF5A4F`. Keep the Sombra gradient, cast shadow and thin base line without a halo. [Migration inventory](../RarityInventory.csv) lists the affected legacy entries. The retired 24-cell bag becomes the 30-cell bag on load. New profiles start with the two-cell pouch. Existing pouches keep their capacity.
- Container loot keeps its [spinning reels](../Heists.md#reel-timing). They drop and bounce together, then stop one at a time. Colour and price climb with the count. Every rarity uses the same half-second count.

## 3D objects

- Detail lives in the textures: relief, shade, dirt, labels and wear with a cause. Not in triangles and not in noise.
- An inside needs things with a use, such as a hatch, a vent or words on a button. More scratches are not more detail.
- Compare a new version with the previous one under the same light before showing it.
- Weapons: worn real metal and polymer, never plastic. The approved base and its UV are frozen.
- On 27 December 2026 the player approved the four V2 profiles and then the second detail pass of all four 3D bases. The [R-38](Reference/R-38.png) is a full-size revolver with a walnut grip. The [T-45](Reference/T-45.png) keeps its round drum, fixed walnut stock and two wooden grips. The [LB-6](Reference/LB-6.png) has an olive bullpup body and compact optic. The [G-200](Reference/G-200.png) has a fixed stock, a carrying handle and a khaki canvas box.
- Preserve the [approved 3D finishes](Reference/WeaponBases.png), split parts, UVs and four hand-built levels in the [R-38](../../Assets/Equipment/Weapons/R38/HANDOFF.md), [T-45](../../Assets/Equipment/Weapons/T45/HANDOFF.md), [LB-6](../../Assets/Equipment/Weapons/LB6/HANDOFF.md) and [G-200](../../Assets/Equipment/Weapons/G200/HANDOFF.md) source folders. On 28 December 2026 the player approved the four in the game: their own hand holds, their [sounds](Weapon-Sound.md) and the R-38 reload, where the cylinder opens, six cases fall and six rounds go in together. Do not change them unasked. All thirteen firearms use Standard, Enhanced and Masterwork. The level is separate from rarity and follows the physical weapon. Reuse the approved model, silhouette and card palette at all three levels. Each firearm has one fixed rarity. Uncommon covers MK4-A, GR-12 and R-38. Epic covers KA-47, R-880, MX7 and T-45. Legendary covers Desert Hawk, PX9-S, VX-9 and AWX. Only G-200 and LB-6 are Mythic.
- Special weapon skins only may use neon colours and a toy-like finish, as approved on 27 December 2026. Keep the approved weapon and its UV intact. Use original artwork and fictional brands only. The player approved VX-9 ZINGUT on 27 December 2026 alongside Original in Collection. Keep its lime and purple wrap, gold tooth, bitten sweet charm and clear magazine. The fruit follows gravity, jumps on shots, empties with use and bounces back into place under the reload reflection. Keep those effects inside the magazine and preserve the original weapon, firing effects and handling.
- The KA-47 is the thin one since 31 December 2026: same length and design, less wide and less tall, with both finishes refitted. Keep its [shape](../../Assets/Equipment/Weapons/KA47/HANDOFF.md). The other weapons follow one at a time and each needs its own approval.
- Every new or rebuilt weapon is sized beside the thin KA-47, a rule of the player since 31 December 2026: slim, and short behind the grip, so it stays out of the body. The KA-47 is the measure, never the size to copy. A sniper rifle stays clearly longer and a machine gun longer than the rifles. The [weapon skill](../../.agents/skills/pryors-weapons/SKILL.md) has the numbers.
- No blue on the weapons, asked by the player on 31 December 2026: the triggers of the VX-9, MX7 and GR-12 are dark steel in every finish and icon, and the trails of the VX-9, MX7, AWX and T-45 are the same light colour as the others.
- The thin PX9-S, VX-9, T-45 and LB-6 replaced the wide ones on 31 December 2026, with the shapes, lengths and full PRYORS paints approved by the player. All thirteen weapons are thin now.
- The thin MX7 and Desert Hawk replaced the wide ones on 31 December 2026, with the shapes, lengths and full PRYORS paints approved by the player.
- The thin MK4-A, R-38, AWX, G-200 and R-880 replaced the wide ones on 31 December 2026, with the shapes, lengths and full PRYORS paints approved by the player. The other weapons follow the same way, one by one.
- The PRYORS paint of the thin KA-47 covers the whole weapon and its level parts, approved 31 December 2026: bone paint with dark runs, bare only where it is broken off.
- The thin GR-12 is approved, 31 December 2026: slimmer receiver, stock and drum at the approved length, both hands fitted to it, and its PRYORS paint as shown to the player.
- The player approved KA-47 GETAWAY on 27 December 2026 alongside Original in Collection. Keep the Stern getaway print, the film strip, the swinging reel and the two-sided magazine. Each shot advances one frame and burns the film further. Reloading seats a fresh strip with a reflection and a 3–2–1 leader. Keep the unmodified KA-47, its handling and its firing effects.
- Method: [3D assets](../../.agents/skills/pryors-3d-assets/SKILL.md) and the skill of each family.

## World

- **Porto bank R2.** In the [detail level](../../Assets/Environments/Interiors/OfficeDetail/README.md), repeat the gallery arch above the main stairs and keep the landing clear. Fit opal diffusers under the street lamp shades. Centre each office display and keyboard on the operator chair and keep the desk lamp clear of the mouse.
- **Porto 31 · Batalha ticket kiosk, approved 29 December 2026.** Keep the [east-facing kiosk](../../Assets/Maps/PortoGaia/TicketKiosk/HANDOFF.md) on the west edge of Praça da Batalha. Preserve its dark domed roof, finial, diamond glazing bars, route panels and worn base. Leave at least 2 m clear for pedestrians.

- **Guindais funicular, approved 29 December 2026.** Two level satin aluminium cabins with broad glass, dark mullions, tubular guards, low lamps, roof vents and grey bellows above the inclined chassis. Keep the passing loop, pale lower station, granite upper portal, maintenance steps and restrained Guindais lettering. Preserve human scale when shortening the track. Use the Porto V3 street and cellar finishes below. Players board and leave at both ends.

- **Porto hillside buildings, 29 December 2026.** Keep the [continuous paint down to street level](Reference/PortoHillside.png) on ordinary houses. The player approved removing the tall granite band and the [depth of the openings and balconies](Reference/PortoDepth.png) shown on lot 401. Preserve the [entrance relief](Reference/PortoDepthEntry.png). The approved finish has [visible granite on the jambs, slabs and supports](Reference/PortoStoneEntry.png) and [painted metalwork seen along the street](Reference/PortoStoneStreet.png). Vary the finish, stone surrounds and number of balconies with frontage width and district.
- **Porto 22 · Casa da Música, approved 29 December 2026.** Keep the [approved exterior and recital hall](../../Assets/Maps/PortoGaia/CasaDaMusica/Detail/HANDOFF.md), the open foyer, two stair routes, timber and metal pipe wall, and interior lighting. See the [front](Reference/PortoMusicFront.png) and [recital room](Reference/PortoMusicHall.png).
- **Porto 25 · Farol de Felgueiras, approved 29 December 2026.** Keep the [lighthouse and walkable pier](../../Assets/Maps/PortoGaia/Felgueiras/HANDOFF.md) as approved in the native views. The high granite wall is on the right when walking out to sea. The tower door faces land and stays closed. The player also approved [the additional detailing](../../Assets/Maps/PortoGaia/FozDetail/HANDOFF.md) in the [approach](Reference/PortoFozApproach.png) and [door](Reference/PortoFozDoor.png) renders.
- **Porto 32 · Santa Catarina, model approved 29 December 2026.** Keep the approved chestnut stall with its roasters and chestnut burrs on the west side of Rua de Santa Catarina. The approved model is shown in [the front view](../../output/porto32-reference/Cart.png) and [counter detail](../../output/porto32-reference/Counter.png).

- **Porto 34 · Garça do Cais, approved in game 29 December 2026.** Follow the [grey heron relief](../../Assets/Environments/Street/Porto34/Concept.png) around corner p0 of lot 79 in Gaia. Keep the head on the front and the wing on the side wall.

- **Porto 28 · Café Vilar, art direction approved 29 December 2026.** On lot 360, Rua de Passos Manuel, keep the original café design with granite and plaster, a glazed frontage and metal CAFÉ VILAR lettering. Inside, keep the dark wood and stone counter, open kitchen in stainless steel, ceramic wall tiles below the dado line, timber floor and small tables.

- **Porto pedestrian connections, approved 1 January 2027.** Follow the [Caminho Novo climb](Reference/PortoCaminhoNovo.png) and the [General Torres forecourt](Reference/PortoGeneralTorres.png) on both banks. Fit flights, granite landings, iron handrails and planted returns to each rise and available frontage. Keep side routes open. Vary plan, orientation, width and the number of approaches. The Rua das Flores study needs less railing. Keep narrow service lanes open, with dropped kerbs and drainage where appropriate.
- **Porto and Gaia streets, approved 29 December 2026.** Follow [study 06](Reference/PortoStreets06.jpg) on both banks. Round continuous granite kerbs follow the carriageway. Keep stone footways, lowered approaches, raised crossings on secondary streets, level crossings on larger routes, restrained white markings, iron drains and covers, and sparse asphalt repairs. Preserve the dedicated bridges and squares.

- **Porto 26 · Jorge Nuno Pinto da Costa mural, 29 December 2026.** The player rejected the simplified portrait. Match the actual painting in the [close view](https://dynamic-media-cdn.tripadvisor.com/media/photo-o/33/33/ca/c3/caption.jpg?w=1536&h=-1&s=1), preserving the facial marks, gesture, clothing, flag and proportions. Use the [street view](https://dynamic-media-cdn.tripadvisor.com/media/photo-o/30/98/09/07/great-mural.jpg?w=400&h=-1&s=1) for its surroundings. Keep the original FC Porto crest on the painted flag. This exception to the real-brand rule applies only to this mural.

- **Gaia cable car.** The player approved the cable car in `output/porto-street/index.html`. Keep twenty silver cabins with smoked windows, three towers and a continuous loop between Cais de Gaia and Jardim do Morro. A leg takes five minutes and each station turnaround takes sixteen seconds. The cabins are scenery only, with no boarding or passenger transport.

- **Douro ferries.** The player approved the two ferries and their quays in the Porto preview (`output/porto-street/index.html`). Keep the boats crossing in opposite directions between Ribeira and Gaia, slowing on approach and waiting seven seconds at each quay. The preview crossing takes 43 seconds each way. Boarding and passenger behaviour remain open.

- **Porto bus stops.** The player approved all five layouts in `output/porto-street/index.html` for the street study. Keep the glazed, compact, double, sheltered and pole-only variants. Vary the spacing and grouping of street furniture on each pavement and leave entrances and pedestrian routes clear. This approval covers the preview layouts only.

- **Water, approved 28 December 2026.** In daylight keep a subtle current on the Douro and stronger waves at sea. Break up reflections, let foam follow the shore and leave short ripples where players pass through the water.

- **Porto E2, approved 28 December 2026.** Keep the [exterior](../../Assets/Environments/Electronics/E2/Exterior.png) and [furnished interior](../../Assets/Environments/Electronics/E2/Interior.png) of the electronics shop on Rua de Serpa Pinto in Gaia. Use the original hall dimensions, both entrances and the five open routes on lot 50.

- **Porto G1, approved 28 December 2026.** Keep the [plan](../../Assets/Environments/G1/PlanV2.png) and [interior](../../Assets/Environments/G1/Interior.png) on Rua de Serpa Pinto in Gaia. The 26 by 27 m lot holds an 18 by 9 m shop. Both opposed doors have 3 m clear width. Keep the 4 m central route clear, one low stocked gondola on the left, the till on the right, and the glazed workshop behind it with a 2.4 m entrance.

- **Porto squares, approved 28 December 2026.** Keep the [six pairs of views](../../Assets/Maps/PortoGaia/Squares/README.md) on the original slopes. Praça da Ribeira opens towards the quay, with granite strips and bollards. Largo de São Domingos has a diagonal crossing and a corner grove. Praça da Batalha keeps an open centre between two rows of trees. Largo Miguel Bombarda has long bands parallel to the river. Largo de Santa Marinha has a garden along one side. Largo Joaquim Magalhães has two offset planted islands. The surrounding study buildings are illustrative. Preserve the actual streets and buildings.

- **Porto coast**, approved 28 December 2026. Between the eastern Ribeira exit and the northern exit, a wide beach and a smaller cove meet the water along an uneven band of wet sand. Dark granite shelves break up the shore. Two paths descend from the streets through low dunes with scattered Pipas V2 shrubs. Preserve the bridge approaches.

- **Porto exits.** The player approved three broad matte white chevrons pointing out of town before the existing departure line on each of the six outer bridges. Keep light tyre wear, no glow or lettering. Both decks of Ponte Luís I stay clear.

- **Ponte Luís I**, approved 28 December 2026. Both decks carry ordinary road traffic. Use matte grey asphalt with light tyre wear, restrained white markings, stone paving and granite kerbs. Keep the arch, lattice and parapets in matte dark grey painted iron with wear at the joints. Granite piers show runoff along the joints.

- **Vegetation.** The player selected [Pipas V2](../../Assets/Environments/Pipas/TreesV2/README.md) for matching trees and shrubs across the worlds. Preserve planting positions and distinctive estate species. Keep the bark continuous through the forks and the roots joined to the base at every detail level.

- **Free for all, approved on 28 December 2026.** The independent [daylight block](Reference/FFA-Map.png) has a central square, a market, a pharmacy, an electronics shop, short pedestrian routes and a road around the outside. The safe yard uses the [vendor truck](Reference/FFA-Truck.png) for kits and a separate vehicle counter. Keep the TestZone independent. The player can repeat the last kit after death or return to the vendor.

- **Convenience shop, closed 27 December 2026.** The player approved the enlarged [TestZone hall](../../Assets/Environments/CornerMarket/README.md). It grew from the [village shop](../../Assets/Environments/CornerMarket/Concept.png) to ten times its footprint, with wide aisles and goods on display that are taken one by one. Keep the tiled facade, granite, cloth awnings and ordinary local groceries. The player approved the [K1 exterior](../../Assets/Environments/CornerMarket/K1/K1Exterior.png) and [interior](../../Assets/Environments/CornerMarket/K1/K1Interior.png) on Rua de Passos Manuel. Keep the four windows, two double runs, 4.4 m entrance and full-size fixtures inside the 27 � 20 m lot. Use the translated MARKET sign.
- **K2, Rua de Serpa Pinto, Gaia.** The player approved the [exterior](../../Assets/Environments/CornerMarket/K2/K2-Exterior.png), [sales floor](../../Assets/Environments/CornerMarket/K2/K2-Interior.png), [checkouts](../../Assets/Environments/CornerMarket/K2/K2-Checkouts.png) and [aisles](../../Assets/Environments/CornerMarket/K2/K2-Aisles.png). Keep the 4.4 m entrance, four double runs with a cross aisle, two counters and full-size groceries within the 27 by 27 m lot.
- **Electronics shop, closed 27 December 2026.** The [TestZone electronics shop](../../Assets/Environments/Electronics/README.md) keeps its 600 m² floor with wide aisles, the brick and concrete building with set-back balconies, inspired by Boavista rather than the old centre, and the dark blue front with bone letters. The player takes the exact product they aim at and its place stays empty. On 1 January 2027 the player replaced holding Use with a single press across all interactions and continuous cash/loot pickups (0.75 seconds between direct pickups; cash and loot continue automatically from one press until empty, full, moved, or interrupted).
- **Pharmacy, closed 27 December 2026.** The [TestZone pharmacy](../../Assets/Environments/Pharmacy/README.md) keeps its tiled upper storey, granite piers and dark green front, the single 810 m² floor with wide aisles, and stock that is all loot: what the player sees in cases, shelves, cabinets and countertops can be taken and disappears.
- **Legendary jeweller, closed 27 December 2026.** The [TestZone jeweller](../../Assets/Environments/LegendaryJeweller/README.md) keeps its arched granite front, clay roof and wrought iron fanlights, the single 900 m² hall with three back rooms, and stock that is all loot. Inside: grey granite floor, never a blown-out white one, walnut dado and mouldings, brass, opal sconces and green velvet only at the displays. No bare walls.
- **Jardim do Morro, Gaia, approved 29 December 2026.** Follow the [aerial layout](Reference/MorroAerial.jpg) and [path view](Reference/MorroPath.jpg) from the approved interactive study. Keep the branching stone paths, sloping lawn, palms around the rocky rise, terraced seating and open views towards the Douro, Ponte Luís I and Serra do Pilar. The study uses [OpenStreetMap contributors](https://www.openstreetmap.org/way/98836111) data under [ODbL](https://www.openstreetmap.org/copyright). The surrounding buildings and estimated elevations do not fix the shared map boundaries.
- **Porto and Gaia by day**, never gloomy: granite, render, clay tiles, granite kerbs. Not a toy town and not a postcard. Use stone in urban blocks and squares and low vegetation on the hills.
- **Porto scenery buildings, V3 approved on 28 December 2026.** Follow the [street](../../Assets/Maps/PortoGaia/River/Facades/Street.png) and [cellar](../../Assets/Maps/PortoGaia/River/Facades/Cellar.png) for the 539 scenery lots. Keep plaster, clay roofs, stone bases, framed windows with projecting sills, occasional iron balconies and high barred cellar vents. Use detailed granite and vary shutter positions between floors. Preserve dedicated playable buildings and entrances.
- **Basement:** blue-grey concrete, dark ceiling, a few warm lamps over the objects. Never brighten it.
- **Pipas:** a closed drive-in cinema on a hill. Keep the parking area level, with uneven curves of different radii at the corners and a gradual blend from earth to grass along the edges and both access roads. No sea theme, coach terminal, bunting or toy colours. Popcorn bursts out in uneven clusters. Each 2 to 3 cm flake has three or four irregular matte cream lobes and a small toasted centre. Flakes tumble, bounce briefly and settle on the counter and ground. Keep the overload, Mei and her reaction and the existing audio.
- **Pipas betting tables and fight ring, approved on 30 December 2026.** Riveted steel [tables](../../Assets/Environments/Pipas/Tables/CONTROL.md) with paper nailed on, a wooden top and a gantry lamp. People walk up and take a place. The [ring](../../Assets/Environments/Pipas/Ring/CONTROL.md) is half-buried lorry tyres joined by heavy chain, four oil drums with warm caged lamps and raked sand in the tone of the yard. Do not redesign them.
- **Pipas hill, approved on 1 January 2027.** Follow the [hill](Reference/PipasHill/hill.png), [overhead](Reference/PipasHill/above.png), [yard](Reference/PipasHill/yard.png), [gallery](Reference/PipasHill/top.png), [sand](Reference/PipasHill/sand.png) and [plan](Reference/PipasHill/plan.png). One ring sits in the hollow. Three flights cross the bank to a gallery above the fighters’ way. Two links meet the steel U. Keep the second way out, the earth clear beside the first flight and the plants on grass. Keep the former site flush with the yard, all three tables fixed and the existing lamps. The flat TestZone stand stays separate. See [measurements and controls](../../Assets/Environments/Pipas/Hill/CONTROL.md).
- **Pipas counter:** [Mei](Reference/Mei.png) replaces Ada. Her approved look is a side-parted black bob at the jaw, an ivory shirt with rolled sleeves, a fitted charcoal waistcoat with a short pencil, a worn steel watch, dark straight trousers and flat leather shoes. Keep her face and hands visible beside three choices in order, Black market, Safe and Talk. Bone paint marks the choice. No private mission or shoe handover at this counter.
- **Mei's market, approved in game on 28 December 2026.** Keep the three [sample offers](../Pipas.md#counter) beside the counter, the pouch balance and the unit price. Show the access fee separately and use Tide for separate unlock and purchase confirmations. The plate is available immediately. ORVEX precedes ADREX.
- **Homes:** they start small, poor and messy and grow. Brick or ranch comes later.
- **Private street rentals, approved 1 January 2027.** All eight plots start vacant on a new profile. Plots 01 to 07 are for rent. The eighth sign offers the street for purchase. Keep the ground walkable and the grass continuous, with only the numbered roadside sign and a local light at night. Keep walls, gates, houses, furniture and basement entrances off vacant land. Confirming a rental builds the first house on that plot with its private yard, open gate, storage and basement. Keep the interaction prompt clear of the lettering and use the Tide confirmation.
- **Private base horizon:** keep the entire neighbourhood inside the fence. Leave more space between trees in the field and on the hills. Trunks meet the slope and the bark continues through the fork. Beyond the fence, low rolling ground with scattered groups of pines and cork oaks gives way to a more distant ridge visible through clearings and from the open entrance. Hide the end of the terrain even from the highest plot.
- **Plantation:** old brick with flaking paint, terracotta floor, caged lamps and the pink light of the plants.
- **Purple key house, closed 27 December 2026.** The [estate](../../Assets/Environments/HouseY/README.md) in the TestZone keeps its 40 by 21 m granite and render front with green shutters, the paved court, the double-height hall with the red stair runner and the gallery around it, and its large furnished rooms. A purple key hanging on the letterbox opens the front door.
- **Legendary house, closed 27 December 2026.** The [watchmaker's house](../../Assets/Environments/Watchmaker/README.md) in the TestZone keeps its two floors of 660 m² each, the huge rooms with wide lanes, the clocks on the long walls and the full furnishing in cream and light wood. A legendary key opens the front door. Legendary houses are this large and are never shown half empty.
- **Cedar Estate, approved 27 December 2026.** The [purple key villa](../../Assets/Environments/CedarEstate/README.md) in the TestZone keeps its ochre render, stone arches and gallery, green shutters and clay roofs, the cobbled forecourt with cypresses, and the open hall with its wooden stair. Do not change unasked.
- **Collector House, closed 27 December 2026.** The [collector's house](../../Assets/Environments/CollectorHouse/README.md) in the TestZone keeps its two floors of 46 × 31 m, the ochre render, granite piers and clay hipped roof on its own planted estate, the open stair in the central hall and 228 pieces lying on tables and counters, each taken on its own. A legendary key opens the front door.
- Never show an empty shell. A room is shown finished and lived in.

## MONSTRO Energy

The [inventory icon](../../Assets/Interface/Inventory/V3/Textures/T_Field_24.png) tilts up to the right. Rotate the print and can together so the claw marks follow the can axis and the lettering follows the rim.

The player approved the diagonal inventory icon, the [white 500 ml model](../../Assets/Equipment/Monstro/Monstro.glb) and the existing stereo sound. Keep the silver scrollwork, three long silver claw marks with black edges, the small eye, black MONSTRO lettering and cyan ENERGY. See the [front artwork](../../Assets/Equipment/Monstro/Monstro.png).

Both hands open the can. The right hand holds it while the left operates the tab and moves away. Only the right hand raises the can and holds it for both sips. Preserve the 3.2 s duration and the approved sound timing. The previous two-handed drinking gesture was rejected. The player approved the revised shoulder motion on Raven and Hush. The tab opens at 0.65 s and the two sips peak at 1.53 and 2.19 s. Use the [recorded motion](../../Content/Pryors/Motion/Monstro.bin) with the [Direto stereo takes](../../Assets/Shared/Audio/Consumables/Monstro/README.md).

## Blood mist

- **Mist** is the approved blood effect. A shot that damages armour or health releases a short dark red splash, a fine expanding mist and scattered drops at the contact. The mist clears in 0.31 seconds and the last drops fall away by 0.61 seconds. Head hits are more compact. Keep bursts legible, with no blood on the camera or lasting wounds. An invisible vest produces the same Mist as an unarmoured body hit, even when it absorbs all the damage. Hits that deal no damage show no blood.

## Characters

- Only **Raven** and **Hush**. Real adult proportions and a defined body. Every new body stands and moves the same way as they do.
- Raven is always called Raven. Her faces are named by type, never with nicknames. She has make-up, face paint and tattoos.
- The player approved Raven's body shape on 27 December 2026: a narrow waist and a fuller bust, with the back running in one soft line from the waist to the thigh. Never a pointed seat or very wide hips. On the same day the player approved fuller thighs, knees and calves under fitted clothes, so the legs follow the hips (`output/raven-legs-01/legs.py`, version 1 Natural). On 28 December 2026 the player approved the silhouette of both characters for the new fitted clothes (`output/waist-01/silhouette.py`): Raven with lower shoulders, thinner arms, a back that tapers to the waist and slimmer hips, Hush with a V torso, a narrow waist and a lower trapezius. The same day the player approved a second round (`output/shape-02/shape.py`): Raven with a round chest that never comes to a point, a slightly thinner waist, a hip curve that tapers to the knee and a jacket that ends at the narrowest point of the waist, and Hush with a thinner, straighter neck. Hands, feet, head, height and joints stay the same. Later that day the player compared before and after on the game bodies with Beginner: Hush takes the new silhouette (`SK_Model_M`), Raven keeps the body she had (`SK_Model_F`) and has the new silhouette only in fitted outfits.
- The player chose [Beginner](Reference/Default-Beginner.png) on 27 December 2026 as the 2D reference for both default outfits. Beginner is the only name of this outfit. Raven wears a cropped charcoal tank with raw edges and short pale grey shorts with a dark gathered waist. Hush is shirtless in sand shorts with a snug gathered waistband, loose legs, a centred front patch pocket and rolled hems just above the knees. Both go barefoot. Keep the black ties and the partial black fingerprint on the front of the wearer's left thigh. The choice is the original long cut on Hush. The player approved the snug fit of his waistband in 3D on 27 December 2026. Keep the elastic close to the waist and the legs loose. Both outfits are the bodies of the game since that day (`SK_Model_F`, `SK_Model_M` and their `T_*_Outfit_*` sheets), and `PryorsSoles.h` follows the bare feet. Raven's thighs, knees and calves follow her hips in one line, the shape called 1 Natural that the player approved on 27 December 2026.
- **Street outfits, open.** On 27 December 2026 the player refused [01 Cut Fence](Reference/Street-01-Cut-Fence.png) after seeing it in motion, because it was baggy. Clothes follow the body: slim or straight trousers, short jackets that end at the waist, few folds and two or three strong blocks of colour. No balloon trousers, bulging pockets or oversized tops. New proposals are under review. Preserve the approved faces, bodies, hair and default wardrobe.
- **Rider, closed.** On 28 December 2026 the player approved the first fitted outfit for both characters and asked for it in the game. Raven wears a cropped white leather racing jacket with black shoulders and elbows, open over a charcoal tank, with high-waisted black leather trousers and boots. Hush wears a fitted black leather jacket with one white band, a white shirt, indigo jeans and black boots. True white, no red, no text or logos. Rider is chosen in Wardrobe, Clothing. Beginner stays the default and the game body is unchanged.
- Hush has beards, scars and tattoos. Never make-up.
- Tattoos cover the whole zone, front and back. The player approved the full leg tattoos of Raven and Hush on 28 December 2026: from the hip, under the shorts, to the ankle, with the foot clear. On the same day the player approved the neck of Raven in four places, front, left, right and nape, with one piece in each: small ones for every place, whole ones for the front and the nape, and five classics for the nape (angel wings, winged sword, bat wings, spider web and lotus). Highlights are fine threads, never whole painted locks.
- On 28 December 2026 the player approved Raven’s Boxer braids 6.1 cm longer. Keep the two plaits close to the head and let only the loose ends bend clear of the collar and duffel when she runs.
- The player approved the Raven and Hush grenade grips on 27 December 2026. Preserve palm alignment, finger contact and release while adjusting locomotion. The player also approved the lateral sprint reversals with a grenade.
- The player approved unarmed boxing for Raven and Hush with a guard, jab and cross, using the local Quaternius motions as the starting point. Keep the existing stride. Armed strikes are outside this decision. The player approved the [boxing implementation](../Boxing.md) on 27 December 2026. A landed punch uses the existing [ElevenLabs impacts](../../Assets/Shared/Audio/Knock/README.md) once per listener. A miss is silent.
- Weapons are carried low, standing and crouched too, by order of the player on 28 December 2026: a long gun in both hands across the chest, a pistol pointing down. This replaces the raised carry. Walking, running and sprinting use the holds approved the same day ([locomotion](../Locomotion.md)). The steps while aiming or holding a grenade and the jumps, approved the same day, are on that page too.
- The player approved longer steps for the run and for the fast steps with a grenade or firing, and closed them on 30 December 2026: 182 steps a minute of 132 cm at the same 400 cm/s ([locomotion](../Locomotion.md)). Only the hips and the legs changed, apart from a slightly wider arm swing in the empty-handed run. Do not change them unasked.
- In the sprint and in every jump a long gun stays still and upright beside the firing shoulder, by order of the player on 29 December 2026: the barrel ahead, the firing elbow close to the body and never inwards, the face ahead. The sprint and its jump share one hold, so the weapon never swings outwards between them. The values are in `PryorsLeapHold.inl`.
- Beside a wall a raised weapon goes across the chest with the muzzle low and the arms down, by order of the player on 30 December 2026. The left hand lets go when its arm would twist and takes hold again further out. The shot never changes ([rule](../Rules/Game.md)). The values are in `PryorsWallHold.inl`.
- A raised pistol is held with both arms well out and the elbows open to their own sides, by order of the player on 31 December 2026: the support elbow 45 degrees out from straight down, the firing one 20. Beside a wall it lets go of the left hand at the same distance as the rifles.
- **Glass of a display, approved 30 December 2026.** A runner with a weapon breaks it with that weapon, and with empty hands with the fist. Seven blows are shared by the thirteen weapons, one take for each weapon and body. The weapon goes round the body and the wrists stay straight ([rule](../Rules/Animation.md)).
- Doors, gates and buttons have no character gesture. A new gesture needs the player's yes, one by one.

## Muzzle flash and smoke

The MK4-A uses **Ports** (03), with short lateral jets and smoke separating around the bore. The Desert Hawk uses **Report** (01), a compact forward flash with a low puff that lifts at the lip. The R-880 uses **Afterburn** (04), a broader flame opening ahead of the barrel and a rolling cloud. Each discharge produces one effect, including a full load of shotgun pellets. Keep the muzzle visible through repeated shots and let smoke drift independently of the weapon.

The PX9-S and VX-9 use smaller **Report** flashes. The MX7 uses **Needle** (02), a short narrow jet. Respect the built-in suppressors on all three. The AWX uses **Ports** with stronger lateral venting at its brake. The KA-47 uses a compact, uneven **Afterburn**. The GR-12 uses a wider **Afterburn** that clears sooner than the R-880 cloud.

**Cinders** (05) adds occasional cooling particles, most often on the KA-47 and the two shotguns. Suppressors reduce light and gas and remove the particles. Smoke overlaps in bursts. The last wisps rise from the muzzle after firing stops.

## Bullet impacts

**Natural** is the approved direction for bullet impacts. Plaster sheds pale dust, stone throws heavier chips, and wood splits into splinters and sawdust. Metal produces a short fan of sparks. Sheet metal sheds paint with fewer sparks. A car window scatters finer fragments than scenery glass. A headlight sheds a smaller shower. Tyres throw short dark crumbs. Unknown surfaces stay quiet. Air has no impact. Keep the hit readable through a burst. Character wounds are separate.

## Helicopter

The player approved a compact civilian helicopter in satin white. The windscreen reaches down to foot level. It has dark skids, a three-bladed main rotor and an exposed tail rotor. Keep it free of logos.

**Flight and crashes, closed 27 December 2026.** The aircraft is light, so every real knock costs control. Blades that touch anything shatter and it falls, whatever the pilot does. Losing the tail rotor leaves it spinning. Hard impacts hurt the pilot, who never drops out in the air. Gentle landings stay gentle. The rules and numbers are in [Helicopter](../Helicopter.md). It flies only in a private session.

## Cars and skins

- **Police fleet body concepts, approved 29 December 2026.** [Patrol and Sergeant](../../Assets/Vehicles/PoliceFleet/Patrol/Concept.png) share the white five-door liftback. [Lieutenant](../../Assets/Vehicles/PoliceFleet/Lieutenant/Concept.png) has the white sports saloon with a separate boot. [Captain](../../Assets/Vehicles/PoliceFleet/Captain/Concept.png) has the wide white performance estate with flared arches, large graphite wheels and oval exhausts. The approved names in rank order are Karsen Scout, Adler Blitz and Stahl Vektor. The [approved police livery](../../Assets/Vehicles/PoliceFleet/Livery.png) uses four short blue diagonals below the front door lettering and two tall ones on the rear door. Keep POLICE in blue on white on both sides and the bonnet. Repeat the blocks on the bonnet edge and bumper corners. The [approved rear markings](../../Assets/Vehicles/PoliceFleet/Rear.png) centre POLICE above the plate with the unit number on the right and three mirrored blue bars on each side of the bumper. Keep the existing plate mounts. The light bar is separate equipment.

- **Admin menu and noclip, approved 29 December 2026.** The [admin menu](HUD.md#admin-menu) is ink over the live world, with no panel: a light wash on the left and only the chosen row painted. Entering noclip, the body turns to ink from the head down, melts and leaves a puddle that dries (effect **Runs**, `Visuals/PryorsInkBody.cpp`, materials in [InkBody](../../Assets/Effects/InkBody/README.md)). Leaving plays it backwards. Do not bring back the other two effects of the study.
- **Admin vehicle placement, approved 1 January 2027.** Show the available position in the world before placing a car, motorcycle or helicopter. Show how far it is from the requested point when the vehicle needs more room. Keep the same K catalogue across playable maps and respect saved online progress.
- **Auroch Sturm, approved 29 December 2026.** Keep the smooth rear shoulders and windscreen rails across all four levels. The stock paint has softer clear coat highlights with a more subdued gloss in recesses. Keep the original colours, skins, glass, camera and the finishes of other cars.

- **Natural** is the approved effect for drifting and hard braking in cars. Each rear tyre follows its own ground contact. Asphalt leaves soft-edged rubber and low pale smoke. Cobbles break up the marks and reduce the smoke. Dirt and sand leave different furrows and throw up dust and grains. Grass flattens under the tyre and sheds small clumps beneath the same pale tyre smoke as asphalt. At a verge, each wheel changes independently. Existing marks and particles keep their original surface.

- New cars are built in white. Paint colours come later, in the workshop. A colour is paint, **not a skin**.
- A car skin covers the car with one simple, sober idea on white, grey or muted tones, wheels included. The models are Redhorn and Timberline. Full illustrations and yellow, red or vivid tones were refused. The branded PRYORS finish is the exception requested by the player.
- **PRYORS Bundle, 27 December 2026.** The player renamed the [Mulligan finish](../../Assets/Vehicles/Tartan/Skins/T_Skin_breakout.png) to PRYORS. Keep its broken cell wall, running ink and the whole approved logo. The same direction applies to the Auroch Sturm and all thirteen firearm designs. The starter Mulligan has ordinary paint. The finish is exclusive to the [Alpha Tester bundle](../PremiumShop.md#pryors-bundle). The player approved [the second pass on all 15 finishes](../../.agents/skills/pryors-weapon-skins/references/pryors-bundle.md), including the grips, receiver shells, ammunition pouch and outer sight housings. Preserve relief, fasteners, glass and working mechanisms.
- For any skin, propose three or four different styles in words and wait for the choice before drawing.

## Sound

- **Police photographs, 1 January 2027.** The player approved the immersive [Cinema mix](../../Assets/Shared/Audio/BookingCinema/README.md) for this scene. Rain at the window, distant traffic, room tone, clothing, the board and footsteps accompany four English lines from the officer and individual breaths, sighs and reactions for Raven and Hush. Keep the lamp, paint and crowbar on the wall's own clock.
- Only what is happening, with silence between actions. No cloth, room, hiss, whoosh or synthetic tones.
- In the menus everything happens in one basement: dry, physical, quiet, under the guitar theme. No music in a match.
- **What the player does is heard in stereo, the world around them in mono with a direction** (approved on 29 December 2026, [bank and method](../../Assets/Shared/Audio/Stereo/README.md)). Each foot, hand and side of the car has its place, and the approved timbre stays the same. Other players never lose their direction. Weapons follow the same rule with their [own bank](Weapon-Sound.md).
- The player's own shot never gets quieter. Birds and wind never cover footsteps.
- In Porto, Marina and the TestZone, the Environment control carries the breeze, leaves, occasional birds and distant road traffic. Buildings soften the street. No simulated footsteps, gunfire, alarms or other combat cues.
- [Breaking glass](../../Assets/Shared/Audio/GlassBreaks/README.md) uses the approved field recordings 11 and 12 for small panes and 13, 14 and 15 for large panes. Each listener draws a take with equal probability within its size. Keep the pharmacy cabinet's first crack separate. Glass hit by gunfire comes from the impact point for everyone, including the shooter. A shot through several panes of one car sounds at the first pane.
- The [truck seller](../../Assets/Shared/Audio/Seller/README.md) at the TestZone window speaks short, dry lines in English in Callum's voice, whatever the interface language. He greets the player on opening and comments on leaving without a sale. Only a completed sale triggers the immediate slap of banknotes and a sale reply. Never overlap his lines.
- [Places and phone](../../Assets/Shared/Audio/PlacesPhone/README.md) uses the ten approved 0.7.5 choices. The phone vibrates once per pulse. Keep the original pickup and hang-up contacts. The street includes distant traffic, the Foz has surf and Pipas has leaves and birds. Keep the extractor and the popcorn motor separate from individual drops and pops.
- [Team and fleet](../../Assets/Shared/Audio/TeamAndFleet/README.md) uses the fifteen approved 0.7.5 choices. Keep marks directional and private to allies. Treat the patient, wheel, panel, stand, impact and boot as physical points. Horns and the burning engine follow the vehicle. Keep the ferry and generic boots separate.
- [Plantation and raids](../../Assets/Shared/Audio/FieldSounds/README.md) use ten approved dry mono contacts at the pot, bench, shelf, loot, key rack or car boot. Only successful actions make sound. Nearby listeners hear the same source from their own position.
- **[Firearms](Weapon-Sound.md)**, approved and closed on 29 December 2026 for the thirteen in the game and as the direction for every future one: a shot that hits at once with a low punch and opens into a wide stereo tail, a silencer with its own recordings, and reloads made of many small metal ticks on the hands' contacts. Each weapon keeps its own character and no take repeats. Do not change them unasked.
- **One family for everything the hands touch** (chosen by the player on 30 December 2026, until there is a definite direction for sound): small, bright, close contacts with a clear order, and no low thump under them. It covers [loot](../../Assets/Shared/Audio/LootTake/README.md), the [inventory](../../Assets/Shared/Audio/Inventory/README.md), consumables, steps, impacts, menus, doors and heists. New sounds follow it. Hits, the shield, the knock and the elimination keep their earlier recordings.
- [Loot take](../../Assets/Shared/Audio/LootTake/README.md): each stroke of the hand sounds like what it takes, in five families (cash, weapon, metal, valuable, large). Only the player hears it.
- [Heists](../../Assets/Shared/Audio/Heists/README.md) use the approved fourteen sounds. The drill varies under load, the vault opens in three stages and the container lid is sheet steel. Only the drill motor and the mechanical alarm bell loop.
- Method: [Sound](../Rules/Sound.md) and [pryors-sound](../../.agents/skills/pryors-sound/SKILL.md).

## The only reference

What this page shows and names is the whole identity. The only reference images are the ones on this page and the ones its area pages mark as approved. Anything else you find in the code, the assets, a study or the git history is not a direction: do not copy it, quote it or propose going back to it.

The approved [camera](Camera.md) stays in third person outside aiming. The player approved iron sights on 28 December 2026. Start over the shoulder, switch with Z while aiming a compatible long gun, and remember the choice per player. Use the MK4-A and MX7 framing in the approved iron sight study. Keep the centre dot, original materials and AWX scope. Accessory optics remain a separate decision.

These were removed from the game and do not return: free first-person movement, bandages, hacking items, every character other than Raven and Hush, cars 0 to 6 and the old one-hand carry beside the thigh.

## Before showing anything

1. Read this page and the page or skill of the area.
2. Put your result next to the approved image of the same family, at the size the player will see it.
3. Ask: is it criminal, raw and real? Is it sober? Can anything be removed? Does it use only the colours and letters above?
4. Fix what fails, then show it. In the delivery, name the rules you followed and the approved image you compared with.
5. If the request goes against a closed decision, say which one and ask before starting. If this page does not answer, propose and wait. Do not invent a direction.

## Keeping this page true

- When the player closes a visual, text or sound decision, update this page in the same commit. Change the line that was there. Do not append a diary.
- Approval of one screen or object is not approval of a direction for the rest.
- Only the player opens a closed decision.
- Keep names and measurements of other games out of this page and out of the repository.
