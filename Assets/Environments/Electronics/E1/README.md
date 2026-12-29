# E1 | Rua dos Clérigos

Player approval covers the 30 × 20 m Porto adaptation, the two-storey exterior, the furnished ground floor and the two open doors. The TestZone and E2 arrangements remain independent. Approved views are Facade.png, Showroom.png and Sales.png in output/porto-e1-prep. The identity controls are home.jpg and basement.jpg. Reuse the parent Electronics materials, products and provenance.

## Runtime

PryorsE1.cpp constructs the hall and terrain transitions on each peer during site 29 initialisation in PortoGaia. River building index 3 is already reserved. Never bake another copy into the level. The site pivot is the finished floor, 4 cm above the site datum. SM_E1Hall has three detail levels and 70 boxes. SM_E1Ground uses triangle collision. Both assets live in Content/Pryors/Environments/Electronics.

The server supplies the register, two breakable cabinets, 90 open displays and the three original heist interactions separately. The camera server is omitted from the static export. The two additional heist containers occupy side-wall gaps to preserve the site loot, alarm, phone objective and refill independently of the 494 retail products. Keep the display position transform in PryorsE1.h aligned with the Blender layout and verify.py.

## Reproduction

The archived Hall and Ground inputs and boxes.json are sufficient for import_e1.py. Run through Tools/RunTest.py with one unattended Development UnrealEditor-Cmd process, NullRHI, no audio, no Live Coding, no analytics and an isolated user directory and log in output. Only import when a change requires it.

To rebuild from source, copy build.py, ground.py and native.py into a fresh output subfolder one level below output. In background Blender 4.5 run build.py on the parent Electronics.blend, ground.py on the resulting E1.blend, then native.py on E1-Site.blend. Keep each script together with its generated inputs. Review the terrain hash, survey and product positions before promoting the new inputs. The perimeter is sampled every 25 cm. The 4 m rear path includes a 1.5 m landing and 10 m run. The 2 m front walk meets the existing pavement. Neither changes the terrain.

Run python -B Assets/Environments/Electronics/E1/verify.py for static clearance and reach. After the joint Development build run python -B Tools/RunTest.py -n 2 -- python -B Assets/Environments/Electronics/E1/network.py. It runs unattended with NullRHI. Check both players, both shoulders, both directions, the slope and the E1_RESULT marker. A successful import alone does not validate network interaction or movement.
