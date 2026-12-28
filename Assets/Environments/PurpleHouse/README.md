# House X

[HouseX](HouseX.py) identifies the reusable building in the asset code. Its four meshes are the shell, fixed interior, door and letterbox. The existing Unreal package path stays stable. The purple key and the TestZone review command are specific to this visit.

Review candidate for PRYORS in the standalone TestZone. The street entrance replaces two closed plots. No other destination is changed. The development launcher option is `Tools/Pryors.ps1 Live -TestZone -PurpleHouse` (port 18644). The console command `Pryors.PurpleHouse` returns the local visitor to the street without touching any item or latch.

## Visit

Try the closed front door. Pick up the purple key hanging from the letterbox to the left of the door when facing it in the game, then interact with the door again. The lock checks kind 143 on the authority. The sample leaves the key in the pack. The key can also be added from K under Heists and Loot. A lost key returns to the hook. The lock opens once per world. The balcony and windows are closed.

The kitchen, storage and downstairs bedroom lead off the entrance. The family room and stair are through the opening to the left as you enter. Upstairs are the bedrooms and study. Nine downstairs and four upstairs fixtures use the existing inventory, search, collection and refill systems. The digital camera (116) starts on the bookcase by the entrance and alternates between shelves on subsequent fills. A shelf taken on its own can refill independently.

## Art and assembly

The current GPT Image reference is [Concept2.png](Concept2.png). The first image records the superseded narrow footprint. The two-storey coastal villa takes cues from twentieth-century homes in Porto and Gaia. Follow [home.jpg](../../../Docs/Identity/Reference/home.jpg) for the subdued palette, ordinary objects and wear at contact points, and [item.jpg](../../../Docs/Identity/Reference/item.jpg) for the inventory family. The key uses a dedicated V3 image. The lock and bow carry the accent. No glow or custom prompt widget is used.

The origin in centimetres is (-6597,2892,0) relative to the town. The street faces -Y. The envelope is 18.3 by 9.4 metres. Finished floors are at 4 and 328 cm. The 136 by 240 cm opening is centred at (0,-460,4). The hinge, moving collision and handle share the left jamb as seen from the street in Unreal. The letterbox is centred at (124,-471.5,118) and the hole in the key aligns with the hook at (124,-483,116). Only the envelope and fixed interior supply structural collision. Furniture and the door have their own actors.

The wall, stair and furnishing meshes share existing project surfaces. The stone, oak and render use private instances. The fittings use the shared SteelProps sheet and numerical paint parameters. [Exterior](Exterior/Exterior.blend), [interior](Interior/Interior.blend) and [entrance](Entrance/Entrance.blend) contain three levels each. The editor import reads the same triangle buffers as Blender. Blender units are metres. The exterior Blender source stores X directly. The room and the fittings mirror X to change handedness. A Blender inspection assembled in exterior coordinates reads left to right in reverse relative to the Unreal street view.

## Rebuild and verify

- Run `Entrance/fittings.py` and `Exterior/check.py` with Python. Use Blender 4.5 in background mode with the scripts in the three asset folders to regenerate the packed files.
- Use the repository Unreal queue with a single editor commandlet, `-ExecutePythonScript=<absolute path to import_house.py> -OnlyIcons=143`. This writes the villa packages and that one inventory texture. Pass `-RenderOffscreen -AllowCommandletRendering` to compile the three private materials. A NullRHI session fails at material compilation. Keep logs under `output/PurpleHouse`.
- Check `Tests/testzone_town.py`, `Tests/town_loot.py`, `Tests/furniture_meshes.py` and `Tests/languages.py`. The placement check compares all 13 fixtures with the actual interior plan. The C++ test checks four visits and the two bookcases.
- With the combined Development build, run `python Tools/RunTest.py -n 1 -- Tests/purple_house.py --development`. Look under `output/PurpleHouse/Play-*` for screenshots and the session log. Inspection renders are separate from in-engine captures.
