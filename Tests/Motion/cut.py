"""Cuts the last layers of the arms out of the game's own source, so ArmLayers.cpp can compile them outside the engine.

Every piece is found by its own text. When one is gone the test stops and says which: move the marker here with the code.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "Source/Pryors"


def find(text, start, name):
    assert text.count(start) == 1, f"{name}: {text.count(start)} times {start!r}, expected once. Update Tests/Motion/cut.py"
    return text.index(start)


def between(text, start, end, name):
    at = find(text, start, name)
    last = text.find(end, at)
    assert last > 0, f"{name}: {end!r} is gone after {start!r}. Update Tests/Motion/cut.py"
    return text[at:last]


def function(text, start, name):
    at = find(text, start, name)
    depth = 0
    for i in range(text.index("{", at), len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if not depth:
            return text[at:i + 1]
    raise AssertionError(f"{name}: {start!r} never closes")


def stub(text, start, new, name):
    return text.replace(function(text, start, name), new)


def bare(text):
    return re.sub(r"^\s*(#include.*|#pragma once|class \w+;|struct FReferenceSkeleton;)\s*$", "", text, flags=re.M)


def pieces(replace=None):
    """The headers ArmLayers.cpp includes, by name. replace maps a source file name to (old, new) edits, for proof.py."""
    replace = replace or {}

    def get(name, folder="Visuals/Characters"):
        text = (CODE / folder / name).read_text("utf-8-sig")
        for old, new in replace.get(name, ()):
            assert old in text, f"{name}: the proof looks for {old!r}"
            text = text.replace(old, new)
        return text

    out = {}
    glass = get("PryorsGlass.h", "Gameplay")
    heads = bare(get("PryorsWeaponStrike.h", "Gameplay/Equipment")) + "".join(bare(get(f"{n}.h")) for n in ("PryorsUnlock", "PryorsHackGesture", "PryorsSmash", "PryorsGesture10"))
    out["Heads.inl"] = "namespace PryorsGlass{" + "\n".join(re.findall(r"^\s*constexpr double[^;]*;", glass, re.M)) + (
        # Only the jewelry counter is struck from above.
        "\nstruct FPane{double Over;}; inline const FPane* Find(int32 Model){static const FPane Front{0},Top{7};return Model==12?&Top:&Front;}}\n"
        # The sounds of the loot are left out, like Sound and Play.
        "namespace PryorsLootSet{enum ESet{None}; struct FRun{double Next=0; void Tick(const void*,ESet){} void Hush(float){}};}\n") + heads
    out["Gesture.inl"] = bare(get("PryorsGesture10.h"))
    unlock, hack = bare(get("PryorsUnlock.cpp")), bare(get("PryorsHackGesture.cpp"))
    unlock = stub(unlock, "void Dress(", "void Dress(APryorsCharacter&){}", "PryorsUnlock.cpp")
    unlock = stub(unlock, "void Play(", "void Play(APryorsCharacter&,ECue){}", "PryorsUnlock.cpp")
    unlock = stub(unlock, "void Sound(", "void Sound(APryorsCharacter&,const FTake&,double){}", "PryorsUnlock.cpp")
    unlock = stub(unlock, "double Gap(", "double Gap(const APryorsCharacter&,const FVector&,double Reach){return Reach;}", "PryorsUnlock.cpp")
    hack = stub(hack, "void Dress(", "void Dress(APryorsCharacter&){}", "PryorsHackGesture.cpp")
    out["Gestures.inl"] = unlock + hack + bare(get("PryorsSmash.cpp"))

    grip, clear = get("PryorsSupportGrip.cpp"), bare(get("PryorsArmClearance.inl"))
    helpers = "\n".join(function(grip, f, "PryorsSupportGrip.cpp") for f in ("void TurnBranch(", "FVector Knee(", "void Reach(", "void ShareTwist("))
    public = "\n".join(function(grip, f"{f}(", "PryorsSupportGrip.cpp") for f in (
        "FQuat PryorsSupportGrip::ElbowFrame", "void PryorsSupportGrip::Forearm", "void PryorsSupportGrip::Rejoin"))
    elbow = function(grip, "FQuat PryorsSupportGrip::ElbowFrame(", "PryorsSupportGrip.cpp")
    declared = "\n".join(re.findall(r"^    (?:void|FQuat) (?:ElbowFrame|Forearm|Rejoin|ReleaseArms|SweepHands|ClearStock|StockTurn|SettleArm)\([^;]*;",
                                    get("PryorsSupportGrip.h"), re.M))
    out["Arms.inl"] = ("namespace PryorsSupportGrip{\n" + declared + "}\n" + elbow + "\nnamespace{\n" + helpers + "}\n" +
                       public.replace(elbow, "") + "\n" + clear)

    body = get("PryorsBodyMesh.cpp")
    out["Turn.inl"] = function(body, "    void TransformBranch(TArrayView<FTransform> Pose,const FReferenceSkeleton& Ref,int32 Root,", "PryorsBodyMesh.cpp")
    out["Limbs.inl"] = between(body, "    const FLimb Arms[]={", "    // Weapon held low", "PryorsBodyMesh.cpp")
    out["Room.inl"] = bare(get("PryorsWeaponRoom.inl"))
    out["Stock.inl"] = bare(get("PryorsStockRoom.inl"))
    out["Leap.inl"] = bare(get("PryorsLeapHold.inl"))
    layers = {'#include "PryorsWeaponRoomPose.inl"': bare(get("PryorsWeaponRoomPose.inl")),
              '#include "PryorsWeaponRoomOver.inl"': bare(get("PryorsWeaponRoomOver.inl"))}
    out["Before.inl"] = between(body, "    // How far the firing hand carries a long gun on its own hold", "    bool bSampled=false;", "PryorsBodyMesh.cpp")
    settle = between(body, "    // Every layer above may turn a hand. Share that turn", "    if (bLoot)\n", "PryorsBodyMesh.cpp")
    over = between(body, "    // A locked piece: both hands on the lock over the finished pose", "    if (SurrenderLift>0.f &&", "PryorsBodyMesh.cpp")
    for line, text in layers.items():
        assert (settle + over).count(line) == 1, f"PryorsBodyMesh.cpp no longer has {line} in its place"
        settle, over = settle.replace(line, text), over.replace(line, text)
    out["Settle.inl"], out["Over.inl"] = settle, over
    out["Share.inl"] = between(get("PryorsBodyMesh.h"), "    // How much the forearms share the turn of the hands", "    int32 LastGripDesign", "PryorsBodyMesh.h")
    return out


def player(replace=None):
    """The headers HoldChange.cpp includes: the motion player whole, but for the water, the repair and the network."""
    name = "PryorsMotionPlayer.cpp"

    def get(file):
        text = (CODE / "Visuals/Characters" / file).read_text("utf-8-sig")
        for old, new in (replace or {}).get(file, ()):
            assert old in text, f"{file}: the proof looks for {old!r}"
            text = text.replace(old, new)
        return bare(text)

    text = get(name)
    for start, new in (("bool PryorsConsume::RepairGASP()", ""), ("FVector PryorsConsume::RepairShift(", ""), ("void FPryorsMotionPlayer::ApplySwim(", ""),
                       ("bool FPryorsMotionPlayer::GroundedForPose(",
                        "bool FPryorsMotionPlayer::GroundedForPose(const APryorsCharacter& Actor) { return !Actor.GetCharacterMovement()->IsFalling(); }")):
        text = stub(text, start, new, name)
    locomotion = (CODE / "Gameplay/PryorsLocomotion.h").read_text("utf-8-sig")
    wide = re.search(r"inline constexpr float WideRun=[^;]*;", locomotion).group()
    return {"PlayerHead.inl": f"namespace PryorsLocomotion{{ {wide} }}\n" + get("PryorsMotionPlayer.h"), "Player.inl": text,
            "Leap.inl": get("PryorsLeapHold.inl"), "CarryHands.inl": get("PryorsCarryHands.inl")}


def swap(replace=None):
    """The headers Swap.cpp includes: everything above, and what UPryorsBodyMesh does between the two in a draw or a swap."""
    name, folder = "PryorsBodyMesh.cpp", CODE / "Visuals/Characters"

    def get(file):
        text = (folder / file).read_text("utf-8-sig")
        for old, new in (replace or {}).get(file, ()):
            assert old in text, f"{file}: the proof looks for {old!r}"
            text = text.replace(old, new)
        return text

    out, body = player(replace) | pieces(replace), get(name)
    # The engine the motion player asks for is written once, in HoldChange.cpp.
    out["Engine.inl"] = between((Path(__file__).parent / "HoldChange.cpp").read_text("utf-8"), "struct FVector4\n", "// The jump of", "HoldChange.cpp")
    out["Cadence.inl"] = "namespace PryorsLocomotion{" + function((CODE / "Gameplay/PryorsLocomotion.h").read_text("utf-8-sig"), "inline constexpr float Cadence(", "PryorsLocomotion.h") + "}"
    out["Draw.inl"] = bare(get("PryorsGesture10.inl").replace('#include "PryorsGesture10Data.inl"', get("PryorsGesture10Data.inl")))
    out["Hold.inl"] = bare(get("PryorsRifleHold.inl"))
    out["Stance.inl"] = between(body, "    // Free hands are never mirrored, so their gait keeps its own side.", "    Body->UpdateDown(*this,", name)
    out["Pace.inl"] = between(body, "    const int32 Pace=Motion.ArmPace();", "    BlendAge+=Dt;", name)
    out["Raise.inl"] = function(body, "void UPryorsBodyMesh::SetUpCarry(", name).split("{", 1)[1].rsplit("}", 1)[0]
    # The upper body of the stride, then the gesture, the holster and the hold of the stride over it.
    out["Upper.inl"] = between(body, "            // The sight pose keeps the joints it was approved with", "        // The eyes still follow the view while", name).rstrip().removesuffix("}")
    out["Compose.inl"] = between(body, "        // Walking and running, the draw and the holster move the arms alone.", "        // Apply the weapon's sampled finger rotations before mirroring", name)
    return out
