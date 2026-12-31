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
    // A reload clears the hand gesture, so its own room does not ask for one.
    ReloadRoom=FMath::FInterpConstantTo(ReloadRoom,bReloading || (bAlone && FPryorsCylinder::Loads(RoomDesign) && Runner->ReloadUntil>Runner->Clock()) ||
        (RoomDesign==PryorsPump::Design && Load.bOn) ? 1.f : 0.f,PoseDelta,1.f/.25f);
    if (const double Share=bAlone ? FMath::SmoothStep(0.,1.,double(ReloadRoom))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)) : 0.; Share>0.)
    {
        // The R-38 comes to the face with the eyes on the ground.
        if (FPryorsCylinder::Loads(RoomDesign)) Move.V[1]+=6.5*FMath::SmoothStep(15.,50.,-double(AimPitch))*Share;
        // Between the cheek and the reload the weapon goes round the chin, and the R-38 over the knee.
        const double Between=4.*ReloadRoom*(1.-ReloadRoom);
        const double Chin=FPryorsCylinder::Loads(RoomDesign) ? 0. : Between*(1.-CrouchUpper);
        Move.V[2]+=2.8*Chin;
        Move.V[3]-=1.5*Chin;
        if (FPryorsCylinder::Loads(RoomDesign))
        {
            Move.V[2]+=3.*Between*CrouchUpper;
            Move.V[3]+=5.*Between*CrouchUpper;
            // On the move the head leans out over the hands.
            const double Since=RoomPhase*PryorsFps::ReloadSeconds(RoomDesign,Runner->WeaponLevel());
            Move.V[1]+=9.*FMath::SmoothStep(.02,.12,Since)*(1.-FMath::SmoothStep(.24,.45,Since))*Share*CrouchUpper*
                LowLean(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton());
        }
        PryorsReloadRoom::Add(Move.V,RoomDesign,Share,
            FMath::Clamp(double(CrouchUpper),0.,1.),LowLean(GetEditableComponentSpaceTransforms(),Mesh->GetRefSkeleton()));
    }
    // Going back to rest, the long stock of the T-45 passes ahead of the firing arm and not through it.
    if (bAlone && RoomDesign==PryorsTrialFit::T45)
    {
        const double Left=Runner->ReloadUntil-Runner->Clock();
        Move.V[1]+=12.*(Left>0. ? 1.-FMath::SmoothStep(.03,.22,Left) : 1.-FMath::SmoothStep(.1,.34,double(LoadedAgo)))*
            FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
    }
    if (bAlone && ShootWeight>0.f)
        PryorsReloadRoom::OverThigh(Move.V,RoomDesign,FMath::SmoothStep(0.,1.,double(ShootWeight))*FMath::Clamp(double(CrouchUpper),0.,1.)*
            FMath::SmoothStep(30.,65.,-double(ViewPitch))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight)));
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
    // The body stops bending before the view does (ShownPitch). The weapon goes on alone, so the barrel always points where the
    // round goes: about the butt in the shoulder, and a pistol about the shoulder itself. Not across the chest beside a wall.
    if (bAlone && Held && bStanding)
    {
        const double Up=FMath::SmoothStep(0.,1.,double(ShootWeight))*AimWeight*(1.-FMath::Clamp(FMath::Max(0.,DrawRise)*3.,0.,1.))*
            (1.-FMath::SmoothStep(0.,1.,double(ReloadRoom)))*FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        const double Past=FMath::DegreesToRadians(double(ViewPitch-AimPitch))*Up;
        const auto* Model=Cast<UStaticMeshComponent>(Held);
        auto& Settled=GetEditableComponentSpaceTransforms();
        const auto& Skeleton=Mesh->GetRefSkeleton();
        const bool bRight=MirrorWeight<=.5f, bPlaced=Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const int32 Shoulder=Skeleton.FindBoneIndex(Arms[bRight ? 1 : 0].Upper);
        if (Up<=0.) { SpotTurn=FQuat::Identity; SpotYaw=0.f; SpotGive=FVector::ZeroVector; }
        if ((FMath::Abs(Past)>1.e-3 || AimSpotShare>0.f || SpotYaw!=0.f || !SpotTurn.Equals(FQuat::Identity,1.e-3)) && Model && Model->GetStaticMesh() && Settled.IsValidIndex(Shoulder) && (bPlaced || Settled.IsValidIndex(GripBone)))
        {
            FTransform Weapon=bPlaced ? Held->GetRelativeTransform() : HeldGrip*GripRight*Settled[GripBone];
            const FBox Box=Model->GetStaticMesh()->GetBoundingBox();
            // Standing, the high stock of the G-200 went into the face: there neither the trunk nor the weapon gives way.
            const double Gives=RoomDesign==PryorsTrialFit::G200 ? FMath::Clamp(double(CrouchUpper),0.,1.) : 1.;
            // The trunk turns to the side of the spot with both arms and the weapon, as far as it goes at ease. The arms give the rest.
            const int32 Back=Skeleton.FindBoneIndex(TEXT("spine_03")), Fist=Skeleton.FindBoneIndex(Arms[bRight ? 1 : 0].End);
            if ((AimSpotShare>0.f || SpotYaw!=0.f) && Settled.IsValidIndex(Back) && Settled.IsValidIndex(Fist))
            {
                double Whole=0.;
                if (AimSpotShare>0.f)
                {
                    const FVector Middle=Settled[Back].GetLocation(), Line=FQuat((Weapon.GetUnitAxis(EAxis::X)^FVector::UpVector).GetSafeNormal(),Past).RotateVector(Weapon.GetUnitAxis(EAxis::X));
                    const FVector Bore=Weapon.TransformPosition(FVector(0.,Box.GetCenter().Y,0.));
                    const double Aside=FVector::Dist2D(AimSpot,Bore);
                    for (int32 I=0;I<8;++I)
                    {
                        const FQuat Round(FVector::UpVector,Whole);
                        const FVector To=AimSpot-Middle-Round.RotateVector(Bore-Middle), Now=Round.RotateVector(Line);
                        Whole=FMath::Clamp(Whole+FMath::Atan2(Now.X*To.Y-Now.Y*To.X,Now.X*To.X+Now.Y*To.Y),-UE_DOUBLE_HALF_PI,UE_DOUBLE_HALF_PI);
                    }
                    const double Most=RoomDesign==PryorsBolt::Design ? 0. : 30.;
                    Whole=FMath::RadiansToDegrees(Whole);
                    Whole=FMath::Clamp(Whole,-Most,Most)*(1.-FMath::SmoothStep(60.,88.,FMath::Abs(Whole)))*FMath::SmoothStep(8.,25.,Aside)*AimSpotShare*Up*Gives;
                }
                SpotYaw=FMath::FInterpConstantTo(SpotYaw,float(Whole),PoseDelta,600.f);
                if (FMath::Abs(SpotYaw)<.02f) SpotYaw=0.f;
                else
                {
                    if (UnderGesture.Num()!=Settled.Num())
                    {
                        UnderGesture=Settled;
                        UnderWeapon=Held->GetRelativeTransform().GetRotation();
                    }
                    const FTransform InHand=Weapon.GetRelativeTransform(Settled[Fist]);
                    const auto Round=[&](const TCHAR* Name,double Degrees)
                    {
                        if (const int32 Bone=Skeleton.FindBoneIndex(Name); Settled.IsValidIndex(Bone))
                            TransformBranch(Settled,Skeleton,Bone,FQuat(FVector::UpVector,FMath::DegreesToRadians(Degrees)),Settled[Bone].GetLocation());
                    };
                    for (const TCHAR* Name:{TEXT("spine_01"),TEXT("spine_02"),TEXT("spine_03"),TEXT("spine_04"),TEXT("spine_05")}) Round(Name,.2*SpotYaw);
                    for (const TCHAR* Name:{TEXT("neck_01"),TEXT("neck_02"),TEXT("head")}) Round(Name,-.2*SpotYaw);
                    Weapon=InHand*Settled[Fist];
                }
            }
            const FVector Butt=Weapon.TransformPosition(FVector(Box.Min.X,Box.GetCenter().Y,0.));
            const FVector Side=(Weapon.GetUnitAxis(EAxis::X)^FVector::UpVector).GetSafeNormal();
            if (UnderGesture.Num()!=Settled.Num())
            {
                UnderGesture=Settled;
                UnderWeapon=Held->GetRelativeTransform().GetRotation();
            }
            const FVector Pivot=WeaponDesigns::IsPistol(RoomDesign) ? Settled[Shoulder].GetLocation() : Butt;
            const FQuat Pitched(Side,Past);
            // The support hand keeps its place on the weapon. Where its arm would run out, the weapon comes to it, towards a point
            // ahead of that shoulder, so the arm does not cross the chest.
            const bool bPistol=WeaponDesigns::IsPistol(RoomDesign);
            const int32 FreeTop=Skeleton.FindBoneIndex(Arms[bRight ? 0 : 1].Upper), FreeFore=Skeleton.FindBoneIndex(Arms[bRight ? 0 : 1].Lower),
                FreeHand=Skeleton.FindBoneIndex(Arms[bRight ? 0 : 1].End);
            const double Low=FMath::Clamp(double(CrouchUpper),0.,1.);
            double FreeReach=0., OnIt=0.;
            FVector Ahead=FVector::ZeroVector, Miss=FVector::ZeroVector;
            if (Settled.IsValidIndex(FreeHand) && Settled.IsValidIndex(FreeFore) && Settled.IsValidIndex(FreeTop))
            {
                const FVector Top=Settled[FreeTop].GetLocation(), Fore=Settled[FreeFore].GetLocation(), Palm=Settled[FreeHand].GetLocation();
                const FVector On=Weapon.InverseTransformPositionNoScale(Palm);
                if (RoomDesign==PryorsTrialFit::G200)
                    Miss=(Weapon.TransformPositionNoScale(FVector(22.,bRight ? -6.8 : 6.8,-13.2))-Palm)*Low*FMath::SmoothStep(.05,.3,double(LoadedAgo))*FMath::SmoothStep(0.,.2,FMath::Abs(Past));
                OnIt=1.-FMath::SmoothStep(26.,36.,(On-FVector(FMath::Clamp(On.X,-12.,60.),0.,0.)).Size());
                FreeReach=((Fore-Top).Size()+(Palm-Fore).Size())*(bPistol ? FMath::Lerp(.9,.88,Low) : .995);
                Ahead=Top+(bPistol ? FVector(0.,25.,-20.) : FVector(0.,130.,-70.));
            }
            const auto Yield=[&](const FQuat& Turn)
            {
                if (OnIt<=0. || Gives<=0. || LoadedAgo<.05f) return FVector::ZeroVector;
                const FVector Top=Settled[FreeTop].GetLocation(), Goal=Pivot+Turn.RotateVector(Settled[FreeHand].GetLocation()+Miss-Pivot), Off=Goal-Top;
                if (Off.Size()<=FreeReach) return FVector::ZeroVector;
                const FVector Way=(Ahead-Goal).GetSafeNormal();
                const double Along=-(Off|Way), Left=Along*Along-Off.SizeSquared()+FreeReach*FreeReach;
                return FVector(Way*(FMath::Clamp(Along-FMath::Sqrt(FMath::Max(0.,Left)),0.,20.)*OnIt*Gives*FMath::SmoothStep(.05,.3,double(LoadedAgo))*FMath::SmoothStep(0.,.2,FMath::Abs(Past))));
            };
            FQuat Spot=FQuat::Identity;
            if (AimSpotShare>0.f)
            {
                // The line of the bore goes through the spot, whatever the weapon turns about.
                const FVector Bore=Weapon.TransformPosition(FVector(0.,Box.GetCenter().Y,0.));
                FQuat Whole=Pitched;
                for (int32 I=0;I<8;++I)
                    Whole=(FQuat::FindBetweenVectors(Whole.RotateVector(Weapon.GetUnitAxis(EAxis::X)),
                        AimSpot-Pivot-Yield(Whole)-Whole.RotateVector(Bore-Pivot))*Whole).GetNormalized();
                Spot=(Whole*Pitched.Inverse()).GetNormalized();
                Spot.EnforceShortestArcWith(FQuat::Identity);
                // What the arms can follow without the weapon leaving the shoulder.
                const double Angle=Spot.GetAngle();
                Spot=FQuat::Slerp(FQuat::Identity,Spot,AimSpotShare*Up*(Angle>1.e-4 ? FMath::Min(1.,FMath::DegreesToRadians(35.)/Angle) : 0.));
            }
            SpotTurn=FMath::QInterpTo(SpotTurn,Spot,PoseDelta,30.f);
            const FQuat WholeTurn=(SpotTurn*Pitched).GetNormalized();
            const FVector Give=SpotGive=FMath::VInterpTo(SpotGive,Yield(WholeTurn),PoseDelta,30.f);
            FTransform Clear=PryorsWeaponRoom::About(Settled,Skeleton,Weapon,Pivot,WholeTurn,bRight,Give);
            if (!Miss.IsNearlyZero(.01)) PryorsWeaponRoom::Arm(Settled,Skeleton,FreeHand,Settled[FreeHand].GetLocation()+WholeTurn.RotateVector(Miss)*OnIt,0.,Settled[FreeHand].GetRotation());
            if (bPistol && Give.Size()>.01)
            {
                // Its elbow out to the side and below, not behind the back.
                const FVector Top=Settled[FreeTop].GetLocation(), Palm=Settled[FreeHand].GetLocation(), Way=(Palm-Top).GetSafeNormal();
                const FVector Now=FVector::VectorPlaneProject(Settled[FreeFore].GetLocation()-Top,Way).GetSafeNormal(),
                    Out=FVector::VectorPlaneProject(FVector((bRight ? 1. : -1.)*.8,.7,-.5),Way).GetSafeNormal();
                PryorsWeaponRoom::Arm(Settled,Skeleton,FreeHand,Palm,FMath::RadiansToDegrees(FMath::Atan2((Now^Out)|Way,Now|Out))*FMath::SmoothStep(0.,6.,Give.Size()),
                    Settled[FreeHand].GetRotation());
            }
            if (AimSpotShare>0.f && WeaponDesigns::IsPistol(RoomDesign) && Settled.IsValidIndex(Fist))
            {
                // With the arms as far as they go, the wrists give the rest of the way to the spot.
                const FQuat Rest=FQuat::FindBetweenVectors(Clear.GetUnitAxis(EAxis::X),AimSpot-Clear.TransformPosition(FVector(0.,Box.GetCenter().Y,0.)));
                const double Angle=Rest.GetAngle();
                if (Angle>1.e-3) Clear=PryorsWeaponRoom::About(Settled,Skeleton,Clear,Settled[Fist].GetLocation(),
                    FQuat::Slerp(FQuat::Identity,Rest,AimSpotShare*Up*FMath::Min(1.,FMath::DegreesToRadians(20.)/Angle)),bRight);
            }
            if (bPlaced) Held->SetRelativeLocationAndRotation(Clear.GetLocation(),Clear.GetRotation());
            for (const bool bSide:{true,false}) PryorsSupportGrip::Forearm(Settled,Skeleton,ForearmShare,bSide);
        }
    }
    // The stock against the firing arm: crouched with the view up, and the long T-45 while it is reloaded. Only the elbow gives way.
    // The R-38 has no stock. Crouched, its elbow came up to the ear on the way in and out of the reload.
    if (bAlone && Held && bStanding)
    {
        const double Clear=FMath::SmoothStep(.25,1.,FMath::Abs(1.-2.*MirrorWeight));
        const double Over=FMath::Max(FMath::SmoothStep(0.,1.,double(ShootWeight))*FMath::Clamp(double(CrouchUpper),0.,1.)*FMath::SmoothStep(15.,40.,double(ViewPitch)),
            RoomDesign==PryorsTrialFit::T45 ? FMath::SmoothStep(0.,1.,double(ReloadRoom)) : 0.)*Clear;
        auto& Settled=GetEditableComponentSpaceTransforms();
        const auto& Skeleton=Mesh->GetRefSkeleton();
        const bool bRight=MirrorWeight<=.5f, bPlaced=Held->GetAttachParent()==this && Held->GetAttachSocketName()==NAME_None;
        const int32 Hand=Skeleton.FindBoneIndex(Arms[bRight ? 1 : 0].End);
        double Wanted=0.;
        // Low before the body, or drawn in beside a wall, the elbow went in through the chest.
        const double Tucked=FMath::SmoothStep(0.,1.,double(ShootWeight))*(1.-FMath::SmoothStep(0.,1.,double(ReloadRoom)))*FMath::Max(
            FMath::SmoothStep(20.,50.,-double(ViewPitch)),FMath::SmoothStep(3.,12.,double(SightReach-SightRoom)));
        if (Over>0. && Settled.IsValidIndex(Hand) && (bPlaced || Settled.IsValidIndex(GripBone)))
            Wanted=PryorsStockRoom::StockSwing(Settled,Skeleton,bPlaced ? Held->GetRelativeTransform() : HeldGrip*GripRight*Settled[GripBone],
                RoomDesign,bRavenHands ? 7.2 : 8.2,bRight)*Over;
        if (FPryorsCylinder::Loads(RoomDesign) && Settled.IsValidIndex(Hand))
            Wanted=PryorsStockRoom::ElbowDrop(Settled,Skeleton,bRight,FMath::Lerp(-42.,18.,Tucked),double(StockElbow))*Clear*
                FMath::Max(FMath::Clamp(double(CrouchUpper),0.,1.),FMath::SmoothStep(20.,50.,-double(ViewPitch)))*
                FMath::SmoothStep(0.,1.,double(FMath::Max(ShootWeight,ReloadRoom)));
        // Quick enough to go out ahead of the stock, and never in one frame.
        StockElbow=FMath::FInterpTo(StockElbow,float(Wanted),PoseDelta,30.f);
        if (StockElbow>.05f && Settled.IsValidIndex(Hand))
        {
            if (UnderGesture.Num()!=Settled.Num())
            {
                UnderGesture=Settled;
                UnderWeapon=Held->GetRelativeTransform().GetRotation();
            }
            PryorsWeaponRoom::Arm(Settled,Skeleton,Hand,Settled[Hand].GetLocation(),bRight ? StockElbow : -StockElbow,Settled[Hand].GetRotation());
            PryorsSupportGrip::Forearm(Settled,Skeleton,ForearmShare,bRight);
        }
    }
    else StockElbow=0.f;
}
