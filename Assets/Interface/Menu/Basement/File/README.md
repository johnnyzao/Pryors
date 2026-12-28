# Police file of the menu

Light version of the still approved by the player on 22 December 2026, and of the ransom approved on 24 December 2026. Made by code, with no outside model or picture.

    blender -b -P build.py -- check         # pieces, texture, pose.json and six pictures to compare

Then run `Tools/Menu/build_menu_basement.py`, with `MENU_ONLY=police_file` to touch nothing else. It imports everything and seats it on a bench by the right wall.

| Piece | Triangles | Moves |
|---|---|---|
| `SM_FileBack` | 158 | With the folder, when it comes and goes over the near edge |
| `SM_FileCover`, `SM_FileLeft`, `SM_FilePhoto`, `SM_FileClips`, `SM_FileStamp` | 92 + 336 + 80 + 160 + 2 | Together, around the fold |
| `SM_FileRight` | 864 | Pulled towards the reader. The second and third UV hold the way of each point to the curled shape. Used twice: the second one is the sheet below |
| `SM_FileLighter` | 608 | Leaves while a ransom is being written |
| `SM_FileNote` | 280 | Note of the ransom, written by the game with cut-out letters |
| `SM_FileNews`, `SM_FileScissors` | 160 + 386 | Bench of whoever asks. The newspaper has holes (`T_FileNews.png`, painted by `news.py`) |
| `SM_FileInstant`, `SM_FileInstantName` | 144 + 48 | Bench of the owner: a photograph of the folder (`T_FileInstant.jpg`) with the print of the stamp over it |

The game writes on the left and right sheets, the stamp and the photograph. `pose.json` holds the numbers that `PryorsMenuSceneFile.cpp` copies and `Tests/file_page.py` compares them.
