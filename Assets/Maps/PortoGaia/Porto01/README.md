# Jardim do Morro

The approved study is recorded in [Identity](../../../../Docs/Identity/README.md). Coordinates are metres, north towards negative Y. The ground follows the original River triangle planes with a 35 mm overlay. Keep the western walking link, the station at (-124,326), its approach and lot 473 clear.

The paths in paths.json were adapted from [OpenStreetMap contributors](https://www.openstreetmap.org/way/98836111) under [ODbL 1.0](https://www.openstreetmap.org/copyright). The derived path data remains under ODbL 1.0. Other planting and furniture coordinates follow the approved study. Rebuild garden.json.gz using Python and Shapely 2.1 or later with python -B Assets/Maps/PortoGaia/Porto01/build.py. The installer needs only the baked archive and project assets.

In the Development editor, load Tools/porto01.py as a module. Run import_models() once per revision to write only the three Porto01 meshes. dry_run() loads the shared level from disk, places twice in memory and checks ground contacts and instance counts. Use it only in an isolated process without unsaved work. For central assembly call place() before V3, omit 467 through 472 and 474 from the facade pass and call verify(world) after reopening. Only central saves the level. Inspect the exposed lot margins, bridge access, station access and canopy clearance in the combined build. The station belongs to 07.
