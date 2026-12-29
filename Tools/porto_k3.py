"""Coordinator hook for River 356. Does not load or save a level on import."""
from math import cos, sin, radians
import unreal as ue

INDEX = 356
YAW = radians(-28.403832227)
LEVEL = '/Game/Pryors/Maps/PortoGaia'


def piece(position, size):
    dx, dy = position.x - 25964.7, position.y + 23702.2
    x, y = dx*cos(YAW) + dy*sin(YAW), -dx*sin(YAW) + dy*cos(YAW)
    z = position.z
    def matches(w, d, h):
        return max(abs(size.x-w), abs(size.y-d), abs(size.z-h)) < .01
    if max(abs(x), abs(y), abs(z-2063.75)) < 1 and matches(16, 11, 18.449):
        return 'body'
    if max(abs(x), abs(abs(y)-275), abs(z-3051.2)) < 1 and matches((5.5**2+1.3**2)**.5+.3, 16.35, .24):
        return 'roof'
    if abs(abs(y)-551.1) < 1 and matches(1.2, .12, 1.85):
        if min(abs(x-i) for i in (-600,-200,200,600)) < 1 and min(abs(z-1776.2-335*i) for i in range(4)) < 1:
            return 'pane'


def remove_shell():
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    found = []
    counts = dict(body=0, roof=0, pane=0)
    for actor in actors.get_all_level_actors():
        if not isinstance(actor, ue.PryorsScenery):
            continue
        if not actor.get_actor_label().startswith(('Porto sand ', 'Porto shade ', 'Porto terracotta ')):
            continue
        group = actor.get_editor_property('pieces')
        ids = []
        for i in range(group.get_instance_count()):
            t = group.get_instance_transform(i, world_space=True)
            kind = piece(t.translation, t.scale3d)
            if kind:
                counts[kind] += 1
                ids.append(i)
        if ids:
            found.append((group, ids))
    ue.log(f'K3 River 356 matching instances {counts}')
    if not found:
        return 0
    assert counts == dict(body=1, roof=2, pane=32), counts
    for group, ids in found:
        for i in reversed(ids):
            assert group.remove_instance(i)
    return 35


if __name__ == '__main__':
    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    assert levels.load_level(LEVEL)
    removed = remove_shell()
    assert remove_shell() == 0
    ue.log(f'K3_MAP_PASS removed={removed} no level save')
