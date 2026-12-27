# Electronics shop

Closed by the player on 27 December 2026, in the TestZone only. Do not change its size, layout or theft without a new request. Run `Tools/Pryors.ps1 Live -TestZone -Electronics` on foot or use `Pryors.Electronics` in the local TestZone. This starts outside the front doors. The ordinary TestZone spawn is unchanged. The plot is across the south guard wall. Steps connect it to the ring road. Follow the centre line from X=0 to Y=-9750 in town coordinates.

## Walkthrough

The interior occupies a 24 × 25 m footprint. The floor is 4 cm above the street, with 4 m overhead, 3.6 m between the front jambs and 3 m between the back jambs. A continuous 6.5 m central aisle connects two 4 m cross aisles. Both outer routes have at least 3 m of clearance through the sales floor. Keep the two exits and all five paths open. The three residential floors and the entrance to their stairs are an exterior shell.

* Walk through the main entrance between two pairs of windows. From inside, look back at the window, aim at a specific laptop, phone, camera or stereo and press E. Do the same at the repair bench, centre islands, low glass counter, wall displays and boxed stock. Moving away or firing interrupts a pending transfer.
* Open the two full-height cabinets with the existing glass interaction. The computer case holds 12 products. The phone case holds another 12 and retains the firewall stack. The till is separate town furniture.
* All 494 pieces have their own physical placements. 470 on open fixtures share 90 server-owned shelf actors. A successful transfer removes that instance. Open displays begin full on a fresh TestZone visit. The two breakable cabinets and till use the town refill rules. Transfer, space, sale prices and permissions use the existing inventory.
* Four TestZone inventory kinds extend the valuables catalogue. Headphones (144, 1×1, 350), Hi-fi unit (145, 2×1, 850), Loudspeaker (146, 1×2, 600) and Television (147, 3×2, 1900). Amplifiers, receivers and cassette decks share the hi-fi entry. Cartons yield the pictured headphones, camera or phone. The original items and heist site 29 have their previous definitions.
* The town plan owns placement, light positions, label, cabinets and register. ElectronicsGrounds.inl owns the forecourt. The local retail centre is (0, -12100). The model uses metres and faces -Y in Blender. Engine coordinates are centimetres with Y mirrored and floor offset applied. Retain the same centre in PryorsElectronics.h and the review command.

## Visual references and rights

The approved [house](../../../Docs/Identity/Reference/home.jpg) and [basement](../../../Docs/Identity/Reference/basement.jpg) guide the daylight, surface response, occupied spaces and contact details. See [the original visual controls](CONTROL.md), [fixtures](inside/CONTROL.md), [products](stock/CONTROL.md) and [surface notes](tiles/README.md). The approved ShopShelf, Counter, GlassCase and CashRegister supply the shop fittings. The hero products use original geometry and a shared atlas. Only categories of portable electronics informed by the private gameplay study were used.

The [Boavista example](https://www.idealista.pt/imovel/34801551/) and [Gaia planning document](https://www.gaiurb.pt/gaiurb/uploads/document/file/269/versao_pdf.pdf#page=14) informed the mixed-use building. [Porto electronics retail](https://www.aquario.pt/engine/contents-menu-contactos_pag) informed the type of business. No third-party building, logo, photograph or game asset is embedded. The shop, product artwork, recipes and assembly were made for this project. GPT Image generated the concept references in `prompts.json`. Use `avenue.png` above the shop, `street.png` for the ground floor only, and `room.png` inside. No concept pixels are applied as textures.

Shared finishes retain their original project provenance and licences. See the [material library](../../Shared/Materials/README.md). The brick variant uses the Town source with an adjusted tint. Its OpenGL normal is converted on Unreal import. The stock atlas, worn enamel and jointed terrazzo address surface details absent from the shared sets. The ceramic pattern from the earlier study is unused on this version. All finishes remain local to this shop.

## Rebuild

1. In a working copy of this folder under a new project `output/` run, use Blender 4.5 in background mode with `--factory-startup --python-exit-code 1 --python <run>/build.py`. The packed blend, close GLB and native streams are sibling files. The engine building excludes products, the three interactive furniture models and offline text. Stock meshes have three levels and share M_Stock.
2. Run `python -B <run>/qa/sign.py` on the fresh GLB to drop the optional tangent binding from untextured lettering. The binary chunk is preserved. Validate the interchange again with Khronos. The 600 m² study yielded zero errors and zero warnings.
3. Run `python -B <run>/stock_table.py Source/Pryors/Gameplay/Modes/Simulation/ElectronicsProducts.inl` after placement changes. Keep products.json, products.bin.gz, boxes.json, shop.json and shop.bin.gz in sync with the C++ table.
4. Use the Unreal test queue with UnrealEditor-Cmd, the Development project, `-ExecutePythonScript=<run>/import_shop.py`, `-RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384` and an absolute log path under the run. Check for ELECTRONICS_IMPORT PASS and ELECTRONICS_PRODUCTS PASS. Use the V3 inventory importer with `-OnlyIcons=144,145,146,147` for the four new textures, then check those icons in a fresh process. Their transparent originals use GPT Image and the standard V3 contour and shadow pass.
5. Check Tests/electronics_stock.py, Tests/testzone_town.py, Tests/town_loot.py and Tests/languages.py. In Development verify the camera, both doors, individual transfers, lack of access from the pavement, both cabinets and the register. Use a regular static mesh component for the building because shared shop glass does not support instancing.

## Checked in the game, 2026-12-27

In Development, on foot and with the player camera: the central aisle to the rear exit, both side aisles and both cross aisles are clear. Nine products taken one by one with E left the display and arrived in the backpack, a television included. Nothing can be taken from the pavement through the window. Both tall cabinets and the till opened with loot. Tested alone in the local TestZone, without other players.

## Previous 120 m² study, 2026-12-27

The original language check covered 2,487 strings. A later run during the separate KA47 skin edit reported one unused translation, `GETAWAY`. The English shop label still maps to `Eletrónica`.

The Unreal import produced 49,219, 22,715 and 3,185 triangles, 24 material slots and 39 collision boxes. Seven triangles inside the floor preserve the material slots at the last level. Render this one building with a regular static mesh component. The shared shop glass has no instanced shader. Inspect both panes from the avenue.

The on-foot test in `output/electronics-01/qa/visit-zm3e8bsw` reached the rear alley at world (1230, 34035), opened both glass cases, and moved a phone into the inventory. See `00-street.png`, `01-windows.png`, `03-interior.png`, `08-computers-used.png` and `10-collected.png`. Both window displays were visible from the street. The town layout, inventory sizes, furniture and language checks passed. The full log check failed on two shared materials used by instanced geometry elsewhere in TestZone, M_HouseFurniture and M_ShopGlass. Keep the unmodified result and log for that run. The placement is for review only.
