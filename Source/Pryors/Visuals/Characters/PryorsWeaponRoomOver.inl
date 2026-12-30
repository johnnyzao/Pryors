// Included by UPryorsBodyMesh::FinalizeBoneTransform after the gestures over the finished arms.
// A blow of the fist at a glass and the weapon's way round the side lean the body over the arm that holds it. The weapon keeps clear by
// the fixed move PryorsWeaponRoom gives each. The limits of the next frame never see it: they start from UnderGesture.
{
    // A blow with the weapon already has its own way round the body.
    const double Blow=PryorsSmash::Active(*Runner) && Runner->Smash.Weapon==INDEX_NONE ? FMath::SmoothStep(0.,1.,double(Runner->Smash.Weight)) : 0.;
    const double Round=FMath::Max(PryorsUnlock::Active(*Runner) ? FMath::Abs(Runner->Unlock.Aside.Shown) : 0.,
        PryorsHackGesture::Active(*Runner) ? FMath::Abs(Runner->HackGesture.Aside.Shown) : 0.)/27.;
    // It fades when the hands leave the weapon, and is back before the weapon shows again.
    const bool bArmed=bHolding && !Runner->Utility && HandGesture.Model!=INDEX_NONE;
    if (bArmed) LeanDesign=HandGesture.Model;
    RoomLean=FMath::FInterpConstantTo(RoomLean,bArmed ? 1.f : 0.f,PoseDelta,1.f/.1f);
    if ((Blow>0. || Round>0.) && RoomLean>0.f && LeanDesign!=INDEX_NONE)
    {
        const auto Move=PryorsWeaponRoom::Over(LeanDesign,bRavenHands ? 0 : 1,Blow,Round,CrouchUpper)
            .Scaled(FMath::SmoothStep(0.,1.,double(RoomLean))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)));
        auto& Leaned=GetEditableComponentSpaceTransforms();
        auto* Held=HeldModel.Get();
        const bool bPlaced=Held && Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const auto& Skeleton=Mesh->GetRefSkeleton();
        const bool bRight=MirrorWeight<=.5f;
        const int32 Gripping=Skeleton.FindBoneIndex(Arms[bRight ? 1 : 0].End);
        if (!Move.IsZero() && Leaned.IsValidIndex(Gripping))
        {
            const FTransform Weapon=bPlaced ? Held->GetRelativeTransform() : HeldGrip*GripRight*Leaned[Gripping];
            const FTransform Clear=PryorsWeaponRoom::Apply(Leaned,Skeleton,Weapon,Move,bRight);
            if (bPlaced) Held->SetRelativeLocationAndRotation(Clear.GetLocation(),Clear.GetRotation());
            for (const bool bSide:{true,false}) PryorsSupportGrip::Forearm(Leaned,Skeleton,ForearmShare,bSide);
        }
    }
}
