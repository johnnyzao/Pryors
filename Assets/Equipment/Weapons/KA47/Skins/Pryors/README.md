# KA-47 full cover, 31 December 2026

Run `python -B Assets/Equipment/Weapons/KA47/Skins/Pryors/full.py output/ka47-rebuild` from the root with NumPy and OpenCV. The two painted layers, thin FBX exports and original occlusion produce all five sheets. This replaces the earlier parts-only recipe. The approved optic foot is unchanged. Only the underside plaster return was resampled.

Keep the shared parts parent. Override Skin, SkinMask and RM on MI_KA47_Pryors_Parts with this finish's Parts, Parts_SkinMask and Parts_ORM respectively. The parent uses red occlusion and sets painted roughness to 0.6 and metallic to zero. Do not replace the ordinary mask or save the meshes.
