"""Run via python Tools/RunTest.py -n 2 -- Tests/dumpster_hands.py --development --port 19674."""
import dumpster

camera_setup = """
            if cmd[0]=='close':
                pc=u.GameplayStatics.get_player_controller(w,0)
                transform=u.Transform()
                # The Blueprint spawn nodes are internal, so invoke their
                # reflected functions with the actual game world.
                statics=u.get_default_object(u.GameplayStatics)
                scale=u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT
                camera=statics.call_method('BeginDeferredActorSpawnFromClass',(
                    w,u.CameraActor,transform,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,scale))
                camera=statics.call_method('FinishSpawningActor',(camera,transform,scale))
                lens=camera.get_components_by_class(u.CameraComponent)[0]
                lens.set_editor_property('constrain_aspect_ratio',False)
                lens.set_field_of_view(94.)
                last.update(camera=camera,pc=pc,side=float(cmd[1]))
                pc.set_view_target_with_blend(camera,0.)
                u.log('DUMPSTER_HANDS camera ready '+task.stem)
                return
"""

camera_follow = """
        if 'camera' in last:
            target=last['target']
            f=target.get_actor_forward_vector()
            r=target.get_actor_right_vector()
            side=last['side']
            focus=target.get_actor_location()+f*54+u.Vector(0,0,131)
            if 'user' in last:
                # The leading hand sits close to the front lip. Track the visible
                # mesh through the lift, keeping the whole forearm in view.
                mesh=last['user'].get_components_by_class(u.SkeletalMeshComponent)
                body=next((m for m in mesh if m.does_socket_exist('hand_l') and m.does_socket_exist('hand_r')),None)
                if body:
                    left=body.get_socket_location('hand_l')
                    right=body.get_socket_location('hand_r')
                    near=left if (left.x-right.x)*r.x+(left.y-right.y)*r.y>0 else right
                    focus=(left+right)*.25+(near if side>0 else left+right-near)*.5
                    focus=focus+f*9
            eye=focus+f*43+r*(side*83)+u.Vector(0,0,24)
            rot=u.MathLibrary.find_look_at_rotation(eye,focus)
            last['camera'].set_actor_location_and_rotation(eye,rot,False,True)
            if last['pc'].get_view_target()!=last['camera']:
                last['pc'].set_view_target_with_blend(last['camera'],0.)
"""


def main():
    suite = vars(dumpster)
    bay = suite['bay']
    probe = suite['probe']
    for marker, code in (("            if cmd[0]=='arm':", camera_setup),
                         ("        if 'target' in last:", camera_follow)):
        assert probe.count(marker) == 1, marker
        probe = probe.replace(marker, code + marker)
    compile(probe, 'dumpster_hands_probe', 'exec')
    suite['probe'] = probe
    flags = suite['flags']
    try:
        bay.start('host', '/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?listen?MaxPlayers=3?PryorsName=Host',
                  *flags, f'-port={bay.args.port}', '-MULTIHOME=127.0.0.1', render=True)
        bay.wait('host', 'PRYORS_TESTZONE_STATE .*humans=1', 180)
        bay.start('guest', bay.endpoint+'?Profile=0?PryorsName=Guest', *flags, render=True)
        for player in suite['players']:
            bay.wait(player, 'PRYORS_TESTZONE_STATE .*humans=2', 150)
        suite['place'](2, 'guest')
        suite['check']()
        suite['command']('host', 'close -1')
        suite['command']('guest', 'close 1')
        time_limit = suite['time'].monotonic()+12
        for player in suite['players']:
            while not any('DUMPSTER_HANDS camera ready' in row for row in bay.tail(player)):
                if suite['time'].monotonic()>time_limit:
                    raise TimeoutError((player, 'camera setup', bay.tail(player)[-12:]))
                suite['time'].sleep(.05)
        suite['travel'](2, 'guest', True, (.53,.65,.90,1.10,1.35,1.62,1.84))
        suite['travel'](2, 'guest', False, (.56,.78,1.05,1.30,1.50,1.75,1.87))
        for player in suite['players']:
            log = (bay.folder/(player+'.log')).read_text(errors='replace')
            assert 'DUMPSTER_POSE' in log, (player, 'missing hand diagnostics')
            assert 'LogPython: Error:' not in log, (player, 'Python camera failure')
            print(player, 'hand frames', log.count('DUMPSTER_POSE'), flush=True)
    finally:
        for process in bay.sessions.values():
            if process.poll() is None:
                process.terminate()
            process.wait(30)


if __name__ == '__main__':
    main()
