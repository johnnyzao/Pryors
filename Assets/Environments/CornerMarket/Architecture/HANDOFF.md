# Market architecture handoff

The [source record](README.md) lists the controls and the rebuild steps. This asset belongs to the single convenience store example for TestZone. Final visual approval belongs to the player in Unreal. The architecture source supplies the following interfaces.

| Interface | Value |
|---|---|
| Name | SM_CornerMarket |
| Static mesh | 22,784 triangles, 16 material sections, 30 shared 1K maps |
| Import | Legacy FBX, convert scene, keep front-X override off, preserve authored UV and normal data |
| Collision | 14 oriented boxes expressed in local coordinates plus one triangular prism in the FBX. Do not generate a wrapping convex hull. |
| Local axes | X right from street, Y towards street, Z up. Units in manifest are cm. |
| Origin | 0,0,0 centre of the structure at grade. No vertical offset required. |
| Access | 200 cm opening centred at X=0. The floor is at +4 through the shop and pavement. |
| Sign | Centre the translated name around X=0 Y=467.5 Z=335, facing +Y. |
| Lighting | Position practical lights below the six diffuser pairs listed in lights_cm. |
| Stock | Keep low displays clear of the doorway and off the handrail at ±111 cm beside the open leaves. |

The playable area ends at the retail ceiling. The three planted pots and four shuttered windows belong to the upper envelope. The store is one combined mesh for the native importer. Keep the integrated pots with the architectural geometry when generating distance levels. The original plant controls are part of the parent study in Concept.png, around screen x=293, 835 and 1288. Their sizes and occupancy vary; the centre one is dry. This addition keeps all 15 collision hulls and the same envelope as the initial fit check.

Inspect integration with the stocked components, translated lettering, glass and lamps active before acceptance. The Blender control images show only construction and are internal diagnostics. No player-facing preview was produced.
