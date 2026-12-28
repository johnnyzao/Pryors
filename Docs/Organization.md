# PRYORS · Playing and developing

## Opening the game

Double-click **Play Pryors** in the root. Unreal starts in game mode with Live Coding. The menu gives access to Play, the Base, the Wardrobe, the TestZone and Settings.

| Goal | From the root |
|---|---|
| Open the development menu | `.\Tools\Pryors.ps1 Live -Menu` |
| Create or update the shortcut on this PC | `.\Tools\Shortcuts.ps1` |
| Go straight into the Base | `.\Tools\Pryors.ps1 Live -Base` |
| Open the Windows edition already installed | `Builds\Pryors\Windows\Pryors.exe` |

To also create the 7 technical shortcuts in `Tools/Shortcuts/`, run `.\Tools\Shortcuts.ps1 -Technical`. They are local to each PC and can point to separate studies. In a new clone, follow the [initial installation](../README.md#getting-started). The installer creates the main entry. The test destinations are also available by [command](../Tools/Pryors.ps1).

<a id="atalhos-técnicos"></a>
## Technical shortcuts

The menu is enough for daily use. The optional shortcuts serve to jump straight to a test. The commands below also work without installing the shortcuts.

| Shortcut | Command |
|---|---|
| Pryors Live | `Tools/Pryors.ps1 Live -Base` |
| Pryors Editor | `Tools/Pryors.ps1 Live` |
| Pryors Wardrobe | `Tools/Pryors.ps1 Live -Wardrobe` |
| Pryors Simulação | `Tools/Pryors.ps1 Live -Simulation` |
| Pryors Treino de equipas | `Tools/Pryors.ps1 Live -Training` |
| Pryors - Caldeira na Baia | `Tools/Pryors.ps1 Live -Simulation -SimulationProfile 0` |
| Pryors Caldeira | `Tools/Caldera/Caldera.ps1 Jogar` after compiling the study |

<a id="encontrar-os-originais"></a>
## Finding the originals

In [Assets](../Assets/) start with the family. Study materials are kept separate from the files in use. Keep credits and licences with the originals.

| Family | Working folders |
|---|---|
| Weapons | [Shared weapon files](../Assets/Weapons/Shared/) gathers models, accessories, audio and the [Lambda studio](../Assets/Weapons/Shared/Audio/Lambda/README.md). |
| Grenades and utilities | [Caldera](../Assets/Grenades/Caldera/) contains models, palette and audio. The [study room](../Tools/Caldera/README.md) has its own project. |
| Vehicles | [Vehicles](../Assets/Vehicles/) contains Garage, Tide, audio and fleet studies. |
| Characters | [Characters](../Assets/Characters/) contains the editable models, the import files and the atelier profile. |
| Wardrobe | [Wardrobe](../Assets/Wardrobe/Models/) gathers the exported outfits. |
| Equipment | [Equipment](../Assets/Equipment/) keeps the three revisions and the kits. |
| Environments | [Foz](../Assets/Environments/Foz/) gathers the clay shapes and the harbour sound. |
| Interface | [Interface](../Assets/Interface/) gathers menu, HUD and the navigation sounds. |
| Common resources | [Shared](../Assets/Shared/) includes the Blender scene with several collections and the common sounds. |

The [importers](../Tools/) bring the originals into [Content/Pryors](../Content/Pryors/). Keep the internal paths `/Game/Pryors/…` when you change the organisation of the originals. The cities are in `PortoGaia.umap` and `Marina.umap`. The menu, the base and the Wardrobe use `Menu.umap` and the TestZone uses `TestZone.umap`. The `Tools/foz_*.py` modules supply the pieces to the generators of the city plans.

## Changing the game

Unreal Engine 5.9 is installed outside the repository. The [Pryors module](../Source/Pryors/Pryors.Build.cs) keeps the build configuration in the root and organises the code by responsibility.

| Folder | Responsibility |
|---|---|
| [Core](../Source/Pryors/Core/) | Session, connection, settings and time played. |
| [Gameplay](../Source/Pryors/Gameplay/) | Rules, characters, city, economy, modes, vehicles and equipment. |
| [Visuals](../Source/Pryors/Visuals/) | Scenery, appearance, animation and vehicle presentation. |
| [UI](../Source/Pryors/UI/) | Menu, HUD and panels. |
| [Audio](../Source/Pryors/Audio/) | Playback and integration of the sounds. |
| [Tests](../Source/Pryors/Tests/) | Test scenarios compiled with the game. The external scripts are in [Tests in the root](../Tests/). |

In VS Code, the file view hides generated folders. `Binaries` holds modules and executables, `Build` contains build data, `Intermediate` and `DerivedDataCache` are Unreal work areas. `Saved` can also contain profiles. The tests use one folder per run in `output`.

To check the organisation, run `python -B Tests/test_layout.py` and `.\Tests\PryorsLaunch.ps1`. The second command simulates launches and validates the shortcut without opening the engine. To test in Unreal, compile and run `.\Tests\Gallery.ps1` with the configuration in use.

### Blender MCP

In the Pryors root, confirm the server with `codex mcp get blender`. The local configuration is in `.codex/config.toml`. If the session does not show the tools, connect an MCP client over `stdio` with the command and environment from that configuration.

To work without an interface, use `get_blendfile_summary_datablocks_for_cli` and then `execute_blender_code_for_cli`. Pass in `blend_file` the absolute path of the original or, for a new job, of `%LOCALAPPDATA%\Programs\Pryors\BlenderMCP\Vazio.blend`. Expand the variable before the call and save the result to another file.

On this PC, the portable installation uses Blender 5.2.5 LTS and the [Blender Lab server](https://projects.blender.org/lab/blender_mcp) at revision `dbbf836ad4`. The local copy of `blender_cli.py` launches Blender with `stdin=subprocess.DEVNULL` to avoid blocking the MCP input on Windows. Test reading and exporting again after updating the server.

## Windows deliveries

Keep one validated version in `Builds/Pryors/Windows` and the ZIP with the SHA-256 sum in `Builds/Pryors`. The launcher and the internal binary belong to the same installation. The executables, preferences and local shortcuts stay out of Git. The approved visual references are in [Docs/Identity](Identity/).
