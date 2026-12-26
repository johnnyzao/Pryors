"""Photographs one home and the street by day and by night in the editor, without opening the game or saving anything.
Run through Tools/RunTest.py with UnrealEditor-Cmd and -RenderOffscreen. Pictures go to output/bairro/night (git-ignored).
STREET_HOMES in the environment lists the houses, such as 1,2,3: 0 to 2 are the phases, 3 is the owner. Without it, phase 1.
Run it with -NoTextureStreaming: the capture does not ask for sharp textures, and the pieces would look blurred."""
import os
import unreal as u
from pathlib import Path

OUT = Path(__file__).resolve().parents[4]/'output/bairro/night'
OUT.mkdir(parents=True, exist_ok=True)
VIEWS = {  # name: eye, aim (cm, world axes), field of view
    'gate': ((-900, 6800, 260), (300, 3000, 200), 80),
    'road': ((-5000, 12800, 260), (3000, 12750, 200), 80),
    'lane': ((0, 11800, 260), (0, 3000, 250), 80),
    'yard': ((400, 2400, 260), (-2500, 200, 170), 80),
    'front': ((-100, -700, 200), (-800, -1150, 150), 80),
    'house': ((-1400, 300, 230), (-2600, -700, 170), 80),
    'living': ((-1600, -1400, 190), (-2500, -800, 110), 90),
    'storage': ((-1800, -1700, 190), (-2400, -2350, 100), 90),
    'gym': ((-3900, -500, 190), (-4700, 300, 100), 90),
    'games': ((-3900, 2100, 190), (-4600, 1200, 100), 90),
    'bath': ((-4400, -1700, 190), (-4900, -2300, 60), 90),
    'garage': ((200, 1600, 230), (1800, 1600, 150), 90),
    'container': ((1300, -700, 220), (1600, -1800, 130), 80),
    'lift': ((1600, -1700, 180), (1600, -2340, 130), 80),
    'wall': ((-1500, 3700, 190), (-2300, 2800, 150), 75),
    'wall-in': ((-1000, 1500, 190), (-1700, 2780, 150), 75),
    'above': ((3500, 6500, 4200), (-1600, 0, 0), 70),
    'field': ((-3000, 13400, 330), (3000, 16500, 300), 80),
    'verge': ((-500, 12700, 170), (900, 12250, 0), 70),
    'lane-close': ((-150, 12300, 170), (0, 11300, 0), 75),
    'paths': ((-300, 2300, 200), (700, 400, 0), 80),
    'plants': ((-900, 700, 200), (-2600, 1500, 60), 80),
    'gate-near': ((-250, 3700, 190), (150, 2780, 150), 75),
    'device': ((300, 2960, 165), (280, 2815, 130), 60),
    'tarp': ((500, 1900, 230), (1500, 1300, 200), 90),
    'house-front': ((-1500, 900, 170), (-2400, -600, 220), 85),
    'house-corner': ((-300, 400, 260), (-2200, -1400, 260), 85),
    'house-back': ((-5600, 2600, 300), (-4000, 0, 250), 85),
    'house-door': ((-1950, -250, 160), (-2150, -620, 130), 80),
    'kitchen': ((-3800, -750, 175), (-4700, -1400, 90), 90),
    'sitting': ((-1650, -750, 175), (-2600, -1400, 90), 90),
}
HOMES = [int(kind) for kind in os.environ.get('STREET_HOMES', '0').split(',')]
# Eye and aim in metres of the plot, for the parts each house adds.
MORE = {
    1: {'gate': ((-6, 48, 2.2), (1, 28, 2.4)), 'front': ((3, 22, 2.4), (-22, -2, 1.8)), 'court': ((-20, 10, 2.2), (-32, 0, 1.6)),
        'security': ((-27, -5, 2), (-33, 1, .8)), 'garage': ((3, 16, 2.4), (18, 16, 1.4)), 'container': ((12, -6, 2.2), (16, -18, 1.4)), 'above': ((35, 65, 42), (-16, 0, 0))},
    2: {'gate': ((-6, 48, 2.2), (1, 28, 2.4)), 'front': ((3, 22, 2.4), (-22, -2, 1.8)), 'court': ((-21, 10, 2.2), (-32, 0, 1.6)),
        'guards': ((-9, 1, 2), (-17, -5, .8)), 'meeting': ((-9, 2.6, 2), (-15, 8, .8)), 'garage': ((3, 16, 2.4), (18, 16, 1.4)),
        'container': ((12, -6, 2.2), (16, -18, 1.4)), 'above': ((35, 65, 42), (-16, 0, 0))},
    # The ranch of the owner.
    3: {'gate': ((-4, 33, 2.4), (-8, 0, 1.6)), 'front': ((0, 16, 3), (-17, -9, 1.6)), 'porch': ((-4.5, -4.8, 1.8), (-22, -6.4, 1.4)),
        'workshop': ((-4, 24, 3.2), (-19, 7, 1)), 'workshop-in': ((-11, 1, 1.8), (-23, 15, 1)), 'living': ((-6.9, -7.7, 2.1), (-15.5, -11.5, .8)),
        'kitchen': ((-6.9, -12.8, 2.1), (-15, -16.2, .8)), 'office': ((-17, -7.8, 2.1), (-22.8, -11.6, .8)), 'bedroom': ((-23.9, -7.8, 2.1), (-30, -11.8, .6)),
        'small-room': ((-30.3, -12.6, 2.1), (-26, -16.4, .5)), 'bathroom': ((-22.7, -12.6, 2.1), (-25, -16.3, .5)), 'guards': ((-21.5, -12.6, 2.1), (-17, -16, .8)),
        'garage': ((4.2, -5.2, 2.2), (-5.5, -12.5, .8)), 'store': ((4.2, -14, 2.2), (-5, -16.3, .8)), 'container': ((11, -8, 2.4), (18, -21, 1.4)),
        'back': ((14, -23, 4), (-22, -15, 1.4)), 'above': ((22, 42, 40), (-10, -4, 0))}
}
# STREET_DEVICES=1 photographs only the security devices, by day. Eye and aim in metres of the plot.
DEVICES = {
    0: {'gate': ((3.6, 30.6, 2), (3.1, 28, 2.2)), 'inside-gate': ((2.4, 24.6, 1.8), (4.2, 27.7, 1.4)), 'gate-side': ((-1, 20, 2), (1, 28, 1.4)), 'door': ((-5, -9.5, 1.9), (-8, -11.5, 2.5)),
        'container': ((11.5, -10, 1.8), (13.2, -12.6, 2.2)), 'camera': ((-17.5, -3, 1.9), (-19.3, -6, 2.6)),
        'unit-a': ((-23.4, -20.6, 1.9), (-24, -23.7, 2.1)), 'unit-d': ((-50.5, 27.2, 1.9), (-53.3, 27, .5)), 'unit-e': ((18.6, 11.2, 1.9), (21.2, 10, 1.6)), 'unit-f': ((18.4, 22.8, 1.9), (21.2, 23.9, 1.9)),
        'decoy-bedroom': ((-29.4, -21.3, 1.7), (-28.6, -23.8, 1.4)), 'decoy-office': ((-33.4, -13.2, 1.7), (-34.3, -15.8, 1.4)), 'decoy-living': ((-21.6, -12.6, 1.7), (-21.2, -15.8, 1.4))},
    1: {'gate': ((3.6, 31, 2), (3.1, 28, 2.4))},
    2: {'gate': ((4, 31.6, 2), (3.1, 28, 2.4))},
    3: {'gate': ((4, 35.6, 2), (3.1, 32, 2.4)), 'door': ((-5, -13.5, 1.9), (-8, -15.5, 2.5)), 'camera': ((-20.5, -5, 1.9), (-22.3, -8, 2.6)), 'unit-e': ((20.6, 10.2, 1.9), (23.2, 9, 1.6))},
}
# STREET_RAID=0,1,2 photographs only the test plots of the trial raid, shut and then open. Eye and aim in metres of the plot.
YARD = {'gate': ((-3, 40, 2.4), (1, 26, 1.6)), 'box': ((2.9, 31.2, 1.75), (3.5, 28, 1.45)), 'cabinet': ((3.2, 24.8, 1.8), (4.2, 27.7, 1.4)), 'lift': ((16, -16, 1.85), (16, -23, 1.3)), 'yard': ((3, 22, 2.6), (-22, -2, 1.4)), 'front': ((-1, -7, 2), (-8, -11.5, 1.4)), 'container': ((12, -7, 2.2), (16, -14, 1.3)), 'cabin': ((16, -24.6, 1.75), (16.6, -18, 1.3)),
        'watch-front': ((-3, -8.5, 1.8), (-8, -12.6, 2.7)), 'watch-gate': ((4, 21, 1.8), (6.4, 27.1, 2.6)), 'watch-container': ((15, -7.5, 1.8), (18.9, -12.6, 2.6)), 'watch-power': ((-18, -27.2, 1.8), (-20.4, -24, 2.6))}
RAID = {
    0: {**YARD, 'car': ((-1.6, 40, 1.9), (1.9, 44.5, .7)), 'rack': ((-19.6, -8.2, 1.7), (-19.3, -6.3, 1.45)), 'grate': ((-25, 18, 2.4), (-29, 14, .2)),
        'power': ((-19, -27, 2), (-22, -24, 1.2)), 'store': ((-18.5, -17, 1.9), (-24, -23.6, 1.2))},
    1: YARD,
    2: {**YARD, 'garage': ((3, 16, 2.4), (18, 16, 1.4))},
}
BY_NIGHT = {'gate', 'front', 'above'}  # the later houses by night, only from outside
steps = []  # home, night or not, name of the picture, view
if os.environ.get('STREET_RAID'):
    HOMES = []
    (OUT/'raid').mkdir(exist_ok=True)
    for kind in (int(value) for value in os.environ['STREET_RAID'].split(',')):
        for shut in (True, False):
            steps += [((kind, shut), False, f"raid/{kind}-{'shut' if shut else 'open'}-{name}", (*[tuple(v*100 for v in point) for point in ends], 85))
                      for name, ends in RAID[kind].items()]
for home in HOMES:
    if os.environ.get('STREET_DEVICES'):
        (OUT/'devices').mkdir(exist_ok=True)
        steps += [(home, False, f'devices/{home}-{name}', (*[tuple(v*100 for v in point) for point in ends], 70)) for name, ends in DEVICES[home].items()]
        continue
    views = {name: (*[tuple(v*100 for v in point) for point in ends], 85) for name, ends in MORE[home].items()} if home else VIEWS
    (OUT/(f'home{home}' if home else '')).mkdir(exist_ok=True)
    for night in (False, True):
        steps += [(home, night, (f'home{home}/' if home else '')+('night-' if night else 'day-')+name, view)
                  for name, view in views.items() if not night or not home or name in BY_NIGHT]
u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/Menu')
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
target = u.RenderingLibrary.create_render_target2d(world, 1280, 720, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
camera = actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector())
lens = camera.capture_component2d
# The game is darker than a capture left alone.
grade = lens.get_editor_property('post_process_settings')
for key, value in dict(override_auto_exposure_method=True, auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL, override_auto_exposure_apply_physical_camera_exposure=True,
                       auto_exposure_apply_physical_camera_exposure=False, override_auto_exposure_bias=True, auto_exposure_bias=-1.2).items(): grade.set_editor_property(key, value)
lens.set_editor_property('post_process_settings', grade)
for key, value in dict(texture_target=target, capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR, capture_every_frame=False,
                       capture_on_movement=False, always_persist_rendering_state=True).items():
    lens.set_editor_property(key, value)
state = {'tick': 0, 'step': 0, 'home': None, 'night': False}


def tick(_):
    try:
        state['tick'] += 1
        if state['tick'] < 90 or state['tick'] % 12:
            return
        if state['step'] == len(steps):
            u.unregister_slate_post_tick_callback(handle)
            u.log('STREET_PHOTOS PASS')
            u.SystemLibrary.quit_editor()
            return
        home, night, name, (eye, aim, view) = steps[state['step']]
        if night != state['night']:
            u.SystemLibrary.execute_console_command(world, 'Pryors.StreetNight')
            state.update(night=night, tick=60)  # time for the sky to be captured again
            return
        if home != state['home']:
            if isinstance(home, tuple):
                if state['home'] is None:
                    u.SystemLibrary.execute_console_command(world, 'Pryors.StreetPreview 0')
                u.SystemLibrary.execute_console_command(world, f"Pryors.RaidPreview {home[0]}{'' if home[1] else ' 1'}")
            else:
                u.SystemLibrary.execute_console_command(world, f'Pryors.StreetPreview {home}')
            state.update(home=home, tick=0)
            return
        eye, aim = u.Vector(*eye), u.Vector(*aim)
        if isinstance(home, tuple):
            plot = u.GameplayStatics.get_all_actors_with_tag(world, 'RaidFrame')[0].get_actor_transform()
            eye, aim = u.MathLibrary.transform_location(plot, eye), u.MathLibrary.transform_location(plot, aim)
        if eye.z > -400: u.SystemLibrary.execute_console_command(world, f'Pryors.StreetGrass {eye.x:.0f} {eye.y:.0f}')
        camera.set_actor_location_and_rotation(eye, u.MathLibrary.find_look_at_rotation(eye, aim), False, False)
        lens.set_editor_property('fov_angle', view)
        for _ in range(6):
            lens.capture_scene()
        u.RenderingLibrary.export_render_target(world, target, str(OUT), f'{name}.png')
        state['step'] += 1
    except Exception as problem:
        u.unregister_slate_post_tick_callback(handle)
        u.log_error(f'STREET_PHOTOS FAIL {problem}')
        u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)
