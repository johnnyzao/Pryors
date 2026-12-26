# Typography

Part of [PRYORS identity](README.md).

Approved by the player on 16 December 2026, in [entry study 02](../../.runtime/previews/pryors-entrada-02/index.html). It replaces Bricolage Grotesque and Roboto in the menus and in the HUD.

| Role | Font | Where |
| --- | --- | --- |
| Title | Archivo Black | Page and panel name. Never on buttons or values. |
| Label | Barlow Condensed Bold | Buttons, tabs, names, prices, ammunition, distances and keys. |
| Text | Barlow Medium | Sentences, descriptions, notices and help. |
| Name | Grenze Gotisch Bold | Titles, names and buttons of the pages with an approved Ink design, such as the settings, the guild cabinet and the store case. |
| Typewriter | Courier Prime Bold | Only what the police typed in the [Police File](Menu.md#police-file). |

- The roles are in [PryorsFonts.h](../../Source/Pryors/UI/PryorsFonts.h), in the `PryorsType` namespace. In the panels use `Label`, `Title` and `Note` or, in the Haze HUD, `Say`, `SayTitle` and `SayNote`. In the menus, `Bold`, `Black` and `Regular` give Label, Title and Text.
- The player chose Grenze Gotisch on 26 December 2026. Only the first letter is a capital, never the whole word. Small text, numbers and captions keep the other faces. Pages without an approved Ink design keep Label. The logo is always the picture, never typed in this font. `FPaper::Gothic` draws it.
- The game file uses the plain X of the font, because the blackletter X reads as an E in MX7 and AWX.
- In Label and Text, all the digits have the same width, so that the ammunition and the prices do not dance.
- For capitals use `PryorsType::Upper`. Unreal's `ToUpper` leaves accented letters in lower case.
- The originals and the SIL OFL licence are in `Assets/Interface/Fonts`. `python Tools/build_fonts.py` regenerates the files in `Content/Slate/Fonts`, with the fixed-width digits and the arrows.

The Ubuntu digits of the hits, approved separately, and the 3D signs in the scenery are left out.
