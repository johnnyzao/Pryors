"""Puts back, one at a time, the mistakes already corrected in the draw, the arms and the holds. The tests must see them all.

python Tests/Motion/proof.py [name]
Works on copies of the source. Run it after changing cut.py, arm_layers.py, weapon_motion.py or the approved references.
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import native
import arm_layers
import hand_before_weapon
import weapon_motion
import weapon_swap

BODY, ROOM, POSE = "PryorsBodyMesh.cpp", "PryorsWeaponRoom.inl", "PryorsWeaponRoomPose.inl"
GESTURE = "PryorsGesture10.inl"
DRAW, LEAP, PLAYER = "PryorsGesture10.h", "PryorsLeapHold.inl", "PryorsMotionPlayer.cpp"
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
    "the hand takes the upright weapon as a sprint jump lands": (hand_before_weapon, PLAYER, "CarryBlend<.45*CarrySpan)", "CarryBlend<.45*CarrySpan && !bLeapArms)"),
    "the hand rises to the upright weapon in a long fall": (hand_before_weapon, PLAYER, "Stance.Arms==1 && !Dashing(CarryClip,CarryVariant);", "Stance.Arms==1 && CarryClip!=Sprint;"),
    "a second change forgets that the weapon is still upright": (hand_before_weapon, PLAYER, "((bCarryDash && CarryBlend<CarrySpan) || ", "(false || "),
    "the arm swings with the pistol still to come": (weapon_swap, BODY, "Class(bDrawing && Draw.Model!=INDEX_NONE ? Draw.Model : int32(DesignIndex()));", "Class(DesignIndex());"),
    "a swapped weapon goes away on the path of a draw": (weapon_swap, POSE, "HandGesture.bAway || HandGesture.bLeaving ?", "HandGesture.bAway ?"),
    "a swapped weapon keeps its hold on the way out": (weapon_swap, BODY, "bWant && !(HandGesture.Initialized && HandGesture.bLeaving);", "bWant;"),
    "the elbow jumps as one weapon takes the place of another": (weapon_swap, GESTURE, "            State.Left=1.;", "            State.Left=0.;"),
}


def main():
    wanted = sys.argv[1:] or MISTAKES
    head, missed = native.takes(), []

    def look(name):
        test, file, now, before = MISTAKES[name]
        edits = {file: [(now, before)]}
        if test is hand_before_weapon:
            return name, test.faults(edits, (0, 7)), []
        if test is weapon_swap:
            return name, test.faults(edits, [(0, 1), (12, 1), (1, 0)]), []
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
