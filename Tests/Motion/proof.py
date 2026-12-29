"""Puts back, one at a time, the mistakes already corrected in the draw, the arms and the holds. The tests must see them all.

python Tests/Motion/proof.py [name]
Works on copies of the source. Run it after changing cut.py, arm_layers.py, weapon_motion.py or the approved references.
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import native
import arm_layers
import weapon_motion

BODY, ROOM, POSE = "PryorsBodyMesh.cpp", "PryorsWeaponRoom.inl", "PryorsWeaponRoomPose.inl"
DRAW, LEAP = "PryorsGesture10.h", "PryorsLeapHold.inl"
# name: test, file, what is there, what was there before
MISTAKES = {
    "the arm spins at a lock or a glass": (arm_layers, BODY, "ShownArms=Under.Num() ? Under : GetComponentSpaceTransforms();", "ShownArms=GetComponentSpaceTransforms();"),
    "the elbow is free in the sprint and the tip shakes": (arm_layers, BODY, "bRight==GripOnRight ? CarryFirm : 0.);", "bRight==GripOnRight ? 0. : 0.);"),
    "the stock is searched again over the strides": (arm_layers, BODY, "const double StockWeight=(1.-StrideRelief)*StockShare;", "const double StockWeight=1.;"),
    "the bolt and the sights shake the weapon": (arm_layers, BODY, "StockRest=!HandGesture.Moving &&", "StockRest=false &&"),
    "the wrist is forced out of the grip over the strides": (arm_layers, BODY, "StrideRelief=Moving*(1.-Aim)*(1.-ReloadArc);", "StrideRelief=0.;"),
    "the weapons go through the body": (arm_layers, POSE, "const double Room=bAlone &&", "const double Room=false && bAlone &&"),
    "the limits start from the moved weapon": (arm_layers, POSE, "            UnderGesture=Settled;\n", ""),
    "crouched fire holds the weapon as if lowered": (weapon_motion, ROOM, "Aimed(AimHigh,AimLowWalk,AimLowSide)", "Aimed(AimHigh,LowerLowWalk,LowerLowSide)"),
    "the draw changes its way with the sprint": (weapon_motion, DRAW, "{ return bPaced ? Pace : Sprint; }", "{ return Sprint; }"),
    "the weapon shows before the hand is there": (weapon_motion, DRAW, "Dt/(.36*Length) : -Dt/.5", "Dt/(.72*Length) : -Dt/.5"),
    "the weapon is lifted by another clock": (weapon_motion, DRAW, "return Smooth(Rise/.6);", "return Smooth(Time/Gesture());"),
    "the legs change after the weapon is away": (weapon_motion, DRAW, "Model==INDEX_NONE || Time<=Length*.5", "Model==INDEX_NONE"),
}


def main():
    wanted = sys.argv[1:] or MISTAKES
    head, missed = native.takes(), []

    def look(name):
        test, file, now, before = MISTAKES[name]
        edits = {file: [(now, before)]}
        if test is weapon_motion:
            rows = test.ask(edits)
            return name, test.rules(rows), test.compare(rows)
        # The same weapons for every mistake: two long guns, a pistol and the AWX with its bolt.
        found = test.layers(edits, (0, 1, 3, 4), head)
        return name, test.rules(found), test.compare(found)

    with ThreadPoolExecutor(3) as pool:
        for name, rules, places in pool.map(look, wanted):
            print(f"{'seen  ' if rules or places else 'MISSED'} {name}: {len(rules)} rules broken, {len(places)} places changed. {(rules + places + [''])[0]}", flush=True)
            missed += [] if rules or places else [name]
    print(f"Proof {'failed' if missed else 'OK'}: {len(wanted) - len(missed)} of {len(wanted)} mistakes seen")
    return bool(missed)


if __name__ == "__main__":
    sys.exit(main())
