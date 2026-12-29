# Porto intertidal sand

The commandlet preserves existing materials. Use `-RebuildPortoSand` when deliberately updating the shader graphs. Use `-AllowCommandletRendering -RenderOffscreen` to compile in the same pass. With `-NullRHI` the editor saves graphs for compilation at the next rendered load.

Run [porto_sand.py](../../../../Tools/porto_sand.py) in the Unreal Python commandlet before rebuilding the Porto ground. It writes `M_Ground_Sand` and `M_Ground_Reef` under `/Game/Pryors/Environments/Ground`. Use one slot across both dry and wet sand so the tide line crosses triangle boundaries continuously.

This finish reuses the [street ground](../Ground/README.md) soil colour, DirectX normal and two-channel ground noise already in Content. It adds no scanned sources, texture copies or third-party licences. The shared Dock 07 library has stone and road finishes but no beach material. The soil scan supplies granular contrast without its original hue or full relief. The original ground textures stay untouched.

The shader projects the fine detail in world XY over 1.15 m with a rotated 2.14 m secondary sample. The 19.7 m and 117 m variation maps break up the tide line and tint. The water surface is at Z −0.05 m in `porto_river.py`. Above that datum, dampness fades between 0.45 and 0.85 m, modulated by both noise channels. Wet grains darken, lose relief and reflect more light. The material uses world-space normals, default dielectric metallic and a roughness range centred on 0.42 wet and 0.91 dry.

The dark reef uses the original street granite colour, DirectX normal and packed masks, projected on all three world axes at 1.65 m. The fourth power of the geometric normal weights the projections. A lower luminance and a damp band up to 1.08 m above water give the rock a distinct response at the waterline.

Check both materials in Porto at ground level and during descent, especially the contact with the water and continuity between triangles. The approved treatment covers the coast only.
