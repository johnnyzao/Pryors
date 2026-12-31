# Source motion

The [surface swimming bank](Swim.md) contains separate tread and forward cycles
for Raven and Hush on the shared driver. It bypasses the legacy gallery slots.
Use `python -B Tests/swimming.py` to check the file, the loop seams and mouth
clearance during cross-fades. After a Development build, run
`python -B Tools/RunTest.py -n 1 -- Tests/swim_pose.py` for the two bodies and
`python -B Tools/RunTest.py -n 3 -- Tests/swim_net.py` for the server, owner and
observer. Both trials use a synthetic water plane. Also check the actual shore
in Porto and Marina before accepting the movement and camera in those maps.

Approved clips, exactly as the `Tools/Atelier/Bake*` exporters write them. They are built on `Tools/Atelier/StudyRig.json`, the study rig. The game does **not** read this folder.

The game reads `Content/Pryors/Motion`, which holds the same clips converted to `SK_Model_F`, the body of Raven and the skeleton of every player. After changing a clip here, convert again:

```powershell
$env:PRYORS_GESTURE11_REF = "$PWD/output/driver.json"
& 'E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe' "$PWD/Pryors.uproject" -run=pythonscript "-script=$PWD/Tools/Atelier/Gesture11Ref.py" -NullRHI -unattended -NoLiveCoding -multiprocess
python -B Tools/Atelier/RetargetDriver.py --new output/driver.json
```

The converter fixes the pelvis height, the pace of the steps, the hand contacts, the pill toss and the cash. Do not edit the results by hand. `output/driver.json` is a working file and stays out of Git.

`Unlock.bin` is the exception. `node Tools/Atelier/BakeUnlock.mjs` solves it directly on the joints of the game's driver, for both bodies, and writes the same file here and in `Content/Pryors/Motion`. Do not convert it. `--check` compares without writing and `python Tests/unlock.py` checks the clock.

`Smash.bin`, the free fist through display glass, is solved on the joints of the game's own driver for both bodies. `node Tools/Atelier/BakeSmash.mjs` reads the approved study in `output/glass-compare`, which stays out of Git, and `python Tests/smash.py` checks the clip, the panes and the times.

`Strike.bin`, the blows with a weapon through the same glass, holds one take for each weapon, body and aim (front standing, front crouched, top of the counter). `node Tools/Atelier/BakeStrike.mjs` reads the study in `output/glass-weapon/game`, which stays out of Git, and `python Tests/strike.py` runs the game's own code over them.

`Stride.bin`, the walk, run and sprint with empty hands, a long gun and a pistol, and the arms of the armed stand, follows the same rule. `node Tools/Atelier/BakeStride.mjs` reads the studies in `output/loco-compare` and `output/step-compare`, which stay out of Git, and writes both copies. `--check` compares without writing and `python Tests/stride.py` checks the clips and the paces.

`RunWide.bin`, the run at its full pace of 400 cm/s with longer steps, was approved on 30 December 2026 and is used above 325 cm/s. `node Tools/Atelier/BakeWideRun.mjs [--check]` reads the study in `output/run-stride`, which stays out of Git, and writes both copies. `python Tests/stride.py` checks it too. `StepWide.bin` holds the fast steps in eight directions at the same pace: `node Tools/Atelier/BakeWideSteps.mjs [--check]` writes it and `python Tests/steps.py` checks it.

`Step.bin`, the steps of a body that faces its aim, and `Leap.bin`, the jumps, follow the same rule. `node Tools/Atelier/BakeSteps.mjs` reads the approved study in `output/step-compare`, which stays out of Git, and writes both copies. `--check` compares without writing and `python Tests/steps.py` checks the clips and the times.

In the jumps the face stays ahead and level, and with a long gun the trunk turns 45% less over the hips and, from the run and the sprint, leans 75% less to the side. The long-gun arms of the jumps are not in the bank: `PryorsLeapHold.inl` holds them still, one hold per weapon and body, and only the standing jump brings the stand it goes back to. The sprint of `Stride.bin` with a long gun takes its firing arm from the same table.

`Reload.bin`, the exchange of the magazine, the drum, the shells and the rounds of all thirteen weapons, standing and crouched, follows the same rule. `python -B Tools/Atelier/BakeReload.py` reads the approved study in `output/reload-animation`, which stays out of Git, and writes both copies. `--check` compares without writing and `python -B Tests/reload_clip.py` checks the clips. `PryorsReloadClip.cpp` draws it over the finished arms; the times of the reload and the pull of the handle are not in it.

`Hack.bin`, the Terminal at the gate device, follows the same rule. `node Tools/Atelier/BakeHack.mjs` reads the approved study in `output/bairro/portao/gesto`, which stays out of Git, and the automation test `Pryors.Animation.HackGesture` checks the clip and the times.

`Boxing.json` contains world-space samples from Quaternius Universal Animation Library Standard, [UAL1_Standard.fbx](https://github.com/IAFahim/humanoid-clips/tree/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24) ([CC0](https://github.com/IAFahim/humanoid-clips/blob/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24/LICENSE.md)), takes `Punch_Jab` and `Punch_Cross`. The shoulder, elbow and wrist samples use the order in `Tools/Atelier/BakeBoxing.mjs`. Run `node Tools/Atelier/BakeBoxing.mjs` to fit the guard and two strikes to the study skeleton, or pass `--check` to verify the result. The baker writes rotation changes from the reference pose directly to `Content/Pryors/Motion/Boxing.bin`. The runtime applies them on the live driver with local blending, retains locomotion below the waist and samples contact at phase 0.45.
