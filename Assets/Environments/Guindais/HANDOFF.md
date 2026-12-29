# Porto 15 · Guindais

The original infrastructure is in GuindaisLine.blend. Run track.py in Blender 4.5 from the project root to export SM_GuindaisLine.fbx. The exported line includes both platforms and the upper stone portal, 26,288 triangles with seven slots. See Cabin/README.md for the two identical 8,724-triangle cars. Both cars and the four landing leaves use the same seven cabin meshes. The stairway and Porto 16 remain separate.

The origin is 18 m along the first Guindais stair segment and 7.65 m west. The floor is 30.05 m above datum. The upper stop is 24 m farther and 6 m higher. The moving base is horizontal. The railhead sits 1.25 m below the central floor. Track offsets are shared by the Blender generator and the native car motion. Keep the 15–45 m and 3.5–10 m limits in the central record.

The editor binds existing Porto V3 granite, bridge iron, paving and pale trim, flight steel and rubber, lift glass and the palette light. No new texture source is required. Check installed materials against daylight street and cellar references, especially reflection and transparency. The markings identify Guindais. The vehicle model supplies the lamp lenses.

## Integration

1. Build Development with APryorsFunicular and the development test. Run python -B Tests/guindais.py from the root for static clearance checks.
2. Run Tests/porto15.py through the queued editor on a reserved copy or after the joint build. Read the shared level, import eight meshes, place twice and reopen only the Porto15 trial. Require PORTO15 RELOAD PASS. The shared installer is Tools/porto15.py. Use build() once before placement, place() after terrain, verify(world) after reopening. Only central saves the shared map.
3. Launch the trial in Development through Tools/RunTest.py with -PryorsGuindaisTest. Require GUINDAIS_RESULT PASS, two rides per passenger. Standalone uses one player. Listen server uses two, initially on opposite platforms. Also check client correction, a late join, obstruction during closing, the approaches from the stairs, camera, bridge sightline, road and wall clearance. Compare frame time, draw calls and memory before and after at the same camera. Do not treat the survey as a game test.

The working defaults are ten seconds at the platform including opening and closing, thirteen seconds in motion and a two-second extension on obstruction. The server replicates the shared time origin. Character movement uses the native moving floor. No new input or passenger inventory is required.

On 29 December 2026 the updated Development copy 3 passed the static survey, Blender reimport, eight mesh imports, double installation, reload and platform checks. See output/porto15-ride/import-1798565284080117100/editor.log and host.log for the isolated single passenger round trip (two completed legs). The listen server and one client joined on port 18215. The server recorded two passengers and four completed legs in output/porto15-ride/pair-1798565838328316400/host.log. The optional MCP listener could not bind port 8000. This test drives character movement on the server and does not measure client camera smoothness, rendering or performance. Central owns shared placement and verification.
