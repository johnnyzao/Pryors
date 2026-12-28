#pragma once
#include "CoreMinimal.h"

class USkeletalMesh;
struct FReferenceSkeleton;

// The approved Forward study, recorded into
// Content/Pryors/Motion/Downed/*.bin at 60 Hz and played at the study's own speed.
// The assisted recovery (Rest onwards) has one clip per body and carries the patient and the helper;
// the helper is recorded in its own frame and stands at HelperPlace from the patient.
namespace PryorsDownClip
{
    enum class EClip : uint8
    {
        Fall, Downed, Forward, Backward, Left, Right, Syringe, Rise,
        SyringeGASP,
        // Raven's clip first, Hush's right after it: see Of.
        Rest, RestHush, Patient, PatientHush, HelpedRise, HelpedRiseHush,
        ReviveStand, ReviveStandHush, ReviveLow, ReviveLowHush,
        HelpStand, HelpStandHush, HelpLow, HelpLowHush, Num
    };

    // The clip of the body that plays it.
    constexpr EClip Of(EClip Raven,bool bHush) { return EClip(uint8(Raven)+uint8(bHush)); }

    EClip SyringeClip();
    FTransform SyringeGrip(float Phase);

    // Crawl stride of the study: one cycle carries the body this far (cm).
    constexpr double CrawlStride=40.;
    constexpr double StowSeconds=.28;
    constexpr double DrawLead=.2;
    // The helper's place in the patient's body frame (+Y front, +X left, cm) and its yaw (degrees).
    // It keeps the hands over the upper back for each pair of bodies.
    inline FVector HelperPlace(bool bHelperHush,bool bPatientHush,bool bLow)
    {
        static const FVector Places[2][2][2]={
            {{{-80.4,23.7,0.},{-71.5,23.5,0.}},{{-80.8,27.6,0.},{-71.9,27.4,0.}}},
            {{{-71.7,25.0,0.},{-68.3,21.3,0.}},{{-72.0,28.9,0.},{-68.7,21.1,0.}}}};
        return Places[bHelperHush][bPatientHush][bLow];
    }
    constexpr double HelperYaw=-90.;
    // The crouched helper stays in the last pose. Its breathing is the last RestLoop seconds of the clip.
    constexpr double RestLoop=2.*UE_DOUBLE_PI/1.9;
    // Seconds from all fours to sitting on the heels, and back before a crawl or a syringe.
    constexpr double SitDown=.6;
    constexpr double SitUp=.4;
    // How far the legs clear the floor halfway through (cm).
    constexpr double SitLift=3.5;

    // Length of a clip in seconds, 0 when it is missing or invalid.
    double Seconds(EClip Clip);

    // A pose being mixed: local bone transforms of one mesh and the study's contact heights.
    struct FMix
    {
        TArray<FTransform,TInlineAllocator<160>> Local;
        double Contacts[6]={};
        bool bValid=false;
    };

    // Samples Clip at Time into Out (Time wraps when bLoop, otherwise clamps).
    bool Sample(const USkeletalMesh& Mesh,EClip Clip,double Time,bool bLoop,FMix& Out);
    // Moves A towards B by Alpha in local space (rotations slerped, translations lerped).
    void Mix(FMix& A,const FMix& B,double Alpha);
    // Builds the component pose of Mix, plants the study's floor contacts on this body and blends
    // it over Pose by Weight. Place carries the clip's body frame into the component (the body's turn,
    // or the helper's spot beside the patient).
    bool Apply(const USkeletalMesh& Mesh,const FMix& Mix,TArrayView<FTransform> Pose,double Weight,const FTransform& Place=FTransform::Identity);
}
