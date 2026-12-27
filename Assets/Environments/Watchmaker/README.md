# Watchmaker's house

Approved by the player on 27 December 2026, furnishing included. The west estate has two playable 30 × 22 m floors, or 1,320 m² gross. The fivefold enlargement replaces both early studies. The workroom retains the scale of its furniture. [Estate.png](reference/Estate.png) is the new exterior reference. [Room.png](reference/Room.png) informs the bench and wall clocks. The [control notes](reference/CONTROL.md) record GPT Image prompts, the revision and the intended wear. The approved visual reference remains [Home](../../../Docs/Identity/Reference/home.jpg).

## Visit

Start a new review window from the root with `Tools/Pryors.ps1 Live -TestZone -LegendaryHouse`. The shortcut is local to this launch and leaves the regular start untouched.

In a standalone Development TestZone use `Pryors.Watchmaker` on foot to face the building at the west end of the driving lanes. The camera stays in third person. The brass key on the projecting window sill to the left of the front door is there for tests. Use the normal interaction binding to pick it up and unlock the door. The back door opens from inside. The lock and the loose key use the same legendary item.

Seven containers surround the workshop, dining space and former packing room downstairs. The open case sits against the wall at the left end of the reception hall when entering. The stair is on the other side of the hall. Upstairs there are four more containers in the library, suite and dressing area. There are 35 stacks at the start of a session, plus the separate watch, ring and necklace. The cabinet contents do not automatically refill.

The rooms are furnished with existing Homes pieces and the shared sofa, listed in `Groups` and `Sofas` in `Visuals/PryorsWatchmaker.inl`. Each group has its own collision block. Keep the 6.20 m passage, both door sweeps, the stair landings and 120 cm in front of every container clear.

## Build and placement

The scripts are relative to the project root. Keep the existing source kit in `output/bairro/primeira-casa/modelo/pecas` available when rebuilding. The saved Blender scene packs its image maps. Opening it does not require the source kit.

* Use `blender -b --factory-startup --threads 3 --python-exit-code 1 -P Assets/Environments/Watchmaker/build.py` with Blender 4.5. The generator writes the blend, a standalone GLB with the two high-detail parts, the FBX exports at three levels, and the slot and triangle manifest. Use the separate gameplay assets for the hinged doors, key, props and containers in Unreal.
* With Bulk active, run `import_house.py` through the project test queue and the Unreal Python commandlet. Use `Tools/RunTest.py -n 1`, UnrealEditor-Cmd, the project, `-ExecutePythonScript=<absolute path>`, `-NullRHI -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics` and an isolated log and profile in a new run under `output/`. The importer only writes to `/Game/Pryors/Environments/Interiors/Watchmaker`. The two static meshes have no automatic collision.
* The local origin is the front corner. A point (x,y,z) in centimetres maps to block-relative (-9650-y,-4650+x,z). The FBX pivot is the centre of the estate at (1500,1100,0) in local coordinates. Its imported axes need a half-turn before the plot rotation. Structural collision, lighting, loose props and the level entrance are in `Visuals/PryorsWatchmaker.inl`. Walking surfaces are at 8 and 428 cm. The 24 treads over 768 cm share a sloped walking surface. Check both landings after edits. Use the stand-alone output of upstairs.py for block and prop locations.
* In Development run the TestZone with an isolated profile, `-game -unattended`, via the same queue. Use `-WatchmakerTest` for fixture, stair and wall checks, then a fresh run with `-LegendaryEntranceTest -ExecCmds=Pryors.TestLegendaryEntrance` for the two door leaves and the key. Use `-RenderOffscreen -WatchmakerViews -WatchmakerRun=<run name> -ExecCmds=Pryors.WatchmakerViews` for a third-person approach and 15 detail shots. The camera override is restricted to that unattended test.

## Materials

Reuse the project's shared Dock07 and home surfaces, the First interior atlases, steel and kitchen details. Check the [material library](../../Shared/Materials/README.md) for the existing provenance. The source meshes and their textures stay untouched. The only new finish is the door surround. None of the available sheets supplies its cream and blue diamond pattern with grout aligned to the recessed opening. The project-authored VibeTextureDesigner recipe in `ceramic.py` produces the local tile set in `tex/`. The repeat is 1.12 m. Base colour is sRGB, normal and packed AO, roughness and metallic are linear. The Unreal import flips the normal green channel.
