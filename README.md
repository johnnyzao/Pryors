# PRYORS

![PRYORS main menu in the basement, next to the Collection bench](Docs/Identity/Reference/menu.jpg)

PRYORS is a third-person multiplayer crime game for Windows, built with **Unreal Engine 5.9**. You start as a small-time criminal with little to your name. You break in, take what you can carry, try to get it home and come back for more.

**In development · alpha 0.7.3** · [Download the installer](https://github.com/johnnyzao/Pryors-Alpha/releases/latest) · [Build from source](#build-from-source)

[The game](#the-game) · [Play](#play) · [Multiplayer](#multiplayer) · [Controls](#controls) · [Development](#development) · [Documentation](#documentation)

## The game

| The basement | The first house |
| --- | --- |
| ![The dark basement, with a workbench, tools, cash and a phone](Docs/Identity/Reference/basement.jpg) | ![A poor, messy first house with a bed, a safe and old newspapers](Docs/Identity/Reference/home.jpg) |

- **Heists.** Houses, shops, pharmacies, jewellers and banks, each with its own locks, alarms and loot. Some doors need a tool, a key or a pass. Anything you have not sold can still be lost. See the [heists guide](Docs/Heists.md).
- **Porto and Gaia.** The open city, by day. The Marina map is on standby.
- **Your own place.** A private street with a house, storage, a garage and a plantation in the basement that keeps growing while you are away.
- **Pipas.** A drive-in cinema on a hill where players meet and nobody can fire.
- **TestZone.** A small town for trying every weapon, car, shop and house.
- **Raven and Hush.** Two characters with their own faces, hair, tattoos and clothes.

### Cars

![Ten cars and two motorcycles, in white](Docs/images/fleet.jpg)

Ten cars and two motorcycles with arcade handling, drifting, body damage, breakable windows and tyres that burst one by one. You start with the **Tartan Mulligan**. Trunks carry loot, and a repair kit gets a damaged car back in shape on the spot.

### Weapons

| Type | Models |
| --- | --- |
| Rifles | MK4-A, KA-47 |
| Precision rifle | AWX |
| Submachine guns | MX7, VX-9 |
| Shotguns | R-880, GR-12 |
| Pistols | PX9-S, Desert Hawk |
| Utilities | Mist, Tremor, Glare, Pitch, Beacon, Kelp, Echo |

Damage depends on the zone hit and the distance. A player who goes down can be revived by a squad mate.

### Playing together

Squads have up to three players and guilds up to 50. There is proximity voice, and a match chat with Global, Squad and Guild channels.

## Play

Download the setup file from the [latest release](https://github.com/johnnyzao/Pryors-Alpha/releases/latest) and run it. It downloads the game, creates the shortcuts and looks for a new version each time you open the game.

The installer is not digitally signed, so Windows may show a SmartScreen warning.

> The files, folders and commands below still use the project's old technical name, `Pryors`.

## Multiplayer

Every player needs the same version of the game.

1. Enter the **TestZone** and press **F4**.
2. One player chooses **Create room** and shares the address on screen.
3. The others enter that address on the same page and choose **Join room**.

To play over different networks, use a private network such as Tailscale. Rooms have no password, so do not open UDP port `7777` to the internet. More in the [network guide](Docs/Team.md#testzone).

## Controls

Defaults from [`PryorsKeys.cpp`](Source/Pryors/Core/PryorsKeys.cpp). Change them in **Settings**.

| Action | Key |
| --- | --- |
| Move · walk · sprint | **WASD** · **Left Alt** · **Shift** |
| Jump · crouch | **Space** · **Left Ctrl** |
| Fire · aim · reload | Left button · right button · **R** |
| Switch shoulder | **N** |
| Swap pistol · change seat | **Q** |
| Interact · enter or leave a car | **E** |
| Brake and drift · look back · horn | **Space** · **X** · **L** |
| Inventory · hotbar | **B** · **1** to **0** or mouse wheel |
| Drop bag · throw bag | **G** · **Z** |
| Ping · proximity voice | Middle button or **Y** · **V** |
| Map · scoreboard · guide | **M** · **Tab** · **H** |
| Settings · leave to base | **Esc** · **Backspace** |

## Development

### Build from source

You need Windows with:

- **Git** and **Git LFS**
- **Unreal Engine 5.9**, with the templates
- **Visual Studio 2022** or its Build Tools, with the C++ tools for x64, the Windows SDK and the .NET Framework SDK 4.8

```powershell
git lfs install
git clone https://github.com/johnnyzao/Pryors.git
cd Pryors
.\Tools\Pryors.ps1 Check
.\Tools\Pryors.ps1 Build
.\Tools\Pryors.ps1 Live -Menu
```

If Unreal is not found, set `UE_ROOT` to the engine folder. If a file is only a few lines of text, run `git lfs pull`.

### Commands

Run them from the project root as `.\Tools\Pryors.ps1 <command>`.

| Command | What it does |
| --- | --- |
| `Check` | Checks the engine, the build tools, the map and the packaged game |
| `Build` | Compiles the editor module |
| `Live -Menu`, `-Base`, `-TestZone`, `-Wardrobe` | Opens the game there, with Live Coding |
| `Editor` | Opens the Unreal editor |
| `Package` | Builds the Windows package |
| `Test -Suite Rules` | Checks rules, map data and sounds without opening Unreal |

### Folders

| Folder | Contents |
| --- | --- |
| [`Source`](Source/Pryors/) | C++ code |
| [`Content`](Content/Pryors/) | Unreal assets and maps |
| [`Assets`](Assets/) | Editable originals: models, art, textures and sound |
| [`Services`](Services/) | Guild and progress services |
| [`Tools`](Tools/) · [`Tests`](Tests/) | Launcher, build queue and importers · automated tests |
| [`Docs`](Docs/) | Rules, identity and guides |

Read [`AGENTS.md`](AGENTS.md) before contributing. Work goes to `main`. Unreal maps and assets cannot be merged, so agree on who edits each one.

## Current limits

- There is no public matchmaking and there are no public servers yet.
- Progress is saved on your PC.
- Prices and rewards are still being balanced.

## Documentation

| Guide | Topic |
| --- | --- |
| [Identity](Docs/Identity/README.md) | How the game looks, reads and sounds |
| [Project guide](Docs/Organization.md) | Folders, shortcuts and Blender |
| [City and base](Docs/OpenBay.md) | Maps, roles, garage and servers |
| [Heists](Docs/Heists.md) · [Economy](Docs/Economy.md) | Sites, loot, prices and rewards |
| [Damage by zone](Docs/DamageByZone.md) | Weapon damage and range |
| [Vehicles](Docs/Identity/Vehicles.md) | Handling, tyres and repairs |
| [Plantation](Docs/Plantation.md) | The basement of the private base |
| [Guilds and squads](Docs/Guilds.md) | Service, invites and emblems |
| [Installer](Docs/Installer.md) | Packaging and releases |

## Credits and licences

The project includes Unreal Engine 5.9 template assets and an effect based on Niagara's `DirectionalBurst`, under Epic's licence terms. Fonts keep their licences in [`Content/Slate/Fonts`](Content/Slate/Fonts/). Credits for other assets are kept beside their originals in [`Assets`](Assets/).

This repository has no licence file. Being able to read it does not give permission to reuse or distribute the code or the assets.
