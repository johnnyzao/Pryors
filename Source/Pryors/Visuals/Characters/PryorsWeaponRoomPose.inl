// Included by UPryorsBodyMesh::FinalizeBoneTransform once the arms are settled, and before the gestures over them.
// The weapon and the arms take the room PryorsWeaponRoom gives them. The settled pose goes to UnderGesture, so the
// limits of the next frame start from it and not from the pose on screen.
{
    const int32 RoomDesign=Runner->DesignIndex();
    const bool bAlone=bHolding && !Runner->Utility && RoomDesign>=0 && RoomDesign<WeaponDesigns::Count;
    const bool bReloading=bAlone && PryorsReload::Running(Runner->ReloadUntil,Runner->Clock(),RoomDesign);
    if (bReloading)
        RoomPhase=FMath::Clamp(1.-(Runner->ReloadUntil-Runner->Clock())/FMath::Max(.1f,PryorsFps::ReloadSeconds(RoomDesign,Runner->WeaponLevel())),0.,1.);
    RoomReload=FMath::FInterpConstantTo(RoomReload,bReloading ? 1.f : 0.f,PoseDelta,1.f/.1f);
    // A weapon that makes way for another goes away as any other. The next one comes out from its own first key.
    if (RoomLast!=INDEX_NONE && HandGesture.Model!=INDEX_NONE && HandGesture.Model!=RoomLast) RoomAway=0.f;
    RoomAway=FMath::FInterpConstantTo(RoomAway,HandGesture.bAway || HandGesture.bLeaving ? 1.f : 0.f,PoseDelta,1.f/.12f);
    RoomLower=FMath::FInterpConstantTo(RoomLower,ShootTarget<.5f ? 1.f : 0.f,PoseDelta,1.f/.12f);
    // The draw is read from the arm, that rises on after its clock has stopped: .36 of the gesture, then .6 s of rise. Taken
    // back before it left the hand, or put away, the weapon goes on from where the arm is and never jumps to another key.
    const double RoomTo=.36*HandGesture.Gesture()+.6*HandGesture.Rise;
    if (!HandGesture.Initialized || HandGesture.Rise>=1.) RoomAfter=FMath::Min(RoomAfter+PoseDelta,1.);
    else if (HandGesture.Model!=RoomLast && HandGesture.Active()) RoomAfter=RoomTo;
    else RoomAfter+=FMath::Clamp(RoomTo-RoomAfter,-4.*PoseDelta,4.*PoseDelta);
    // Off while the weapon crosses to the other shoulder.
    const double Room=bAlone && HandGesture.Model!=INDEX_NONE ? FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)) : 0.;
    PryorsWeaponRoom::FMove Move;
    if (Room>0.)
    {
        PryorsWeaponRoom::FState State;
        State.Walk=FMath::SmoothStep(0.,1.,double(RoomWalk));
        State.Side=FMath::SmoothStep(0.,1.,double(RoomSide));
        State.Run=FMath::SmoothStep(0.,1.,double(CarryStride));
        State.Sprint=HandGesture.PaceOf(FMath::SmoothStep(0.,1.,double(CarrySprint)));
        State.Low=CrouchUpper;
        State.Carry=Motion.Carry();
        State.Leap=Motion.LeapShare();
        Motion.LeapWay(State.Way);
        State.Gesture=HandGesture.Initialized ? FMath::Clamp(HandGesture.Time/HandGesture.Gesture(),0.,1.) : 1.;
        State.Drawn=RoomAfter/HandGesture.Gesture();
        State.Away=FMath::SmoothStep(0.,1.,double(RoomAway));
        State.Aim=ShootWeight;
        State.Lower=FMath::SmoothStep(0.,1.,double(RoomLower));
        State.Reload=RoomPhase;
        State.Loading=RoomDesign==PryorsPump::Design ? Load.Body : FMath::SmoothStep(0.,1.,double(RoomReload));
        if (RoomDesign==PryorsBolt::Design && WorkingBolt())
        {
            State.Bolt=BoltSeconds();
            State.Working=BoltShot.At>=0. ? 1. : 1.-FMath::SmoothStep(0.,PryorsBolt::ShotCut,Runner->Clock()-BoltShot.CutAt);
        }
        Move=PryorsWeaponRoom::Of(HandGesture.Model,bRavenHands ? 0 : 1,State).Scaled(Room);
    }
    // Another weapon, or hands taken by something else: what is left of the last move fades instead of ending in one frame.
    const int32 RoomKey=bAlone ? HandGesture.Model : INDEX_NONE;
    const bool bStanding=Runner->StandingOnFoot() && !Runner->Downed() && !IsSimulatingPhysics();
    if (RoomKey!=RoomLast)
        for (int32 I=0;I<PryorsWeaponRoom::Values;++I) RoomGap[I]=RoomMove[I]-Move.V[I];
    RoomFade=!bStanding ? 0. : RoomKey!=RoomLast ? 1. : FMath::Max(0.,RoomFade-PoseDelta/.12);
    RoomLast=RoomKey;
    for (int32 I=0;I<PryorsWeaponRoom::Values;++I)
    {
        Move.V[I]+=RoomGap[I]*FMath::SmoothStep(0.,1.,RoomFade);
        RoomMove[I]=bStanding ? Move.V[I] : 0.;
    }
    if (bAlone || RoomFade>0.)
    {
        // The hand can release its socket before the rescue gesture takes over.
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        if (!Move.IsZero() && (bPlaced || GetEditableComponentSpaceTransforms().IsValidIndex(GripBone)))
        {
            auto& Settled=GetEditableComponentSpaceTransforms();
            const auto& Skeleton=Mesh->GetRefSkeleton();
            const bool bRight=MirrorWeight<=.5f;
            const FTransform Weapon=bPlaced ? Held->GetRelativeTransform() : HeldGrip*GripRight*Settled[GripBone];
            UnderGesture=Settled;
            UnderWeapon=Held ? Held->GetRelativeTransform().GetRotation() : FQuat::Identity;
            const FTransform Clear=PryorsWeaponRoom::Apply(Settled,Skeleton,Weapon,Move,bRight);
            if (bPlaced) Held->SetRelativeLocationAndRotation(Clear.GetLocation(),Clear.GetRotation());
            for (const bool bSide:{true,false}) PryorsSupportGrip::Forearm(Settled,Skeleton,ForearmShare,bSide);
        }
    }
}
