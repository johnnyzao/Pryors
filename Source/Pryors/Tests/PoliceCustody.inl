// Included by the authority-only, three-player pursuit probe in Development.
if (Arg.StartsWith(TEXT("custody-")) && FParse::Param(FCommandLine::Get(),TEXT("PryorsCustodyTest")))
{
    auto* GM=World->GetAuthGameMode<APryorsGameMode>();
    auto* PC=CastChecked<APryorsPlayerController>(OfficerPawn->GetController());
    const double Now=ThiefPawn->Clock();
    static FTransform BeforeDesk;
    if (Arg==TEXT("custody-desk") || Arg==TEXT("custody-return"))
    {
        BeforeDesk=OfficerPawn->GetActorTransform();
        OfficerPawn->SetActorLocation(PryorsMaps::Dispatch(World),false,nullptr,ETeleportType::TeleportPhysics);
    }
    if (Arg==TEXT("custody-leave"))
        OfficerPawn->SetActorTransform(BeforeDesk,false,nullptr,ETeleportType::TeleportPhysics);
    if (Arg==TEXT("custody-pistol") || Arg==TEXT("custody-empty") || Arg==TEXT("custody-remote"))
        GM->CityAction(OfficerPawn,1);
    if (Arg==TEXT("custody-rifle")) GM->CityAction(OfficerPawn,3);
    auto* Unit=GM->Patrol.Officer(0);
    if (Arg.StartsWith(TEXT("custody-stage")) || Arg.StartsWith(TEXT("custody-street")))
    {
        const bool Street=Arg.StartsWith(TEXT("custody-street"));
        const auto* Anchor=Street ? Unit : OfficerPawn;
        if (!Anchor) return;
        // Put the guest on real ground in front of an existing actor. The
        // district-local coordinates in BAY_STATE are not world coordinates.
        for (int32 Turn : {0,90,-90,180})
        {
            const FRotator Facing(0,Anchor->GetActorRotation().Yaw+Turn,0);
            const FVector At=Anchor->GetActorLocation()+Facing.Vector()*(Street ? 840. : 155.);
            FCollisionQueryParams Query(SCENE_QUERY_STAT(PolicePlacement),false,Anchor);
            Query.AddIgnoredActor(ThiefPawn);
            FHitResult Floor;
            if (!World->LineTraceSingleByChannel(Floor,At+FVector(0,0,45),At-FVector(0,0,220),ECC_Visibility,Query) ||
                Floor.ImpactNormal.Z<.8) continue;
            const FVector Spot=Floor.ImpactPoint+FVector(0,0,96);
            if (World->LineTraceTestByChannel(Anchor->GetPawnViewLocation(),Spot,ECC_Visibility,Query) ||
                World->OverlapBlockingTestByChannel(Spot,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(43.f,90.f),Query)) continue;
            ThiefPawn->StartLife(Spot,FRotator(0,Facing.Yaw+180,0));
            ThiefPawn->GetController()->ClientSetRotation(FRotator(-10,Facing.Yaw+180,0),true);
            if (!Street) PC->SetControlRotation(FRotator(-15,Facing.Yaw,0));
            break;
        }
    }
    if (Arg==TEXT("custody-call") && Unit)
        GM->Patrol.Report(*GM,ThiefPawn->GetActorLocation(),INDEX_NONE,Suspect->GetPlayerId());
    if (Arg==TEXT("custody-wanted")) Suspect->AddCivilianKill(false);
    if (Unit)
    {
        const FVector At=Unit->GetActorLocation();
        const FVector Goal=GM->Patrol.Goal(0);
        UE_LOG(LogTemp,Display,TEXT("POLICE_PATROL step=%s phase=%d x=%.0f y=%.0f z=%.0f range=%.1f goal=%.1f linked=%d"),
            *Arg,GM->Patrol.Phase(0),At.X,At.Y,At.Z,FVector::Dist(At,ThiefPawn->GetActorLocation()),
            FVector::Dist(Goal,ThiefPawn->GetActorLocation()),int32(ThiefPawn->ArrestingOfficer.Get()==Unit));
    }
    if (Arg==TEXT("custody-dispatch"))
    {
        const FVector FirstPoint(110,220,330),SecondPoint(440,550,660);
        PC->Dispatch.Record(*PC,Now-5.,29,-1,FirstPoint);
        PC->Dispatch.Record(*PC,Now,30,-1,SecondPoint);
        const bool Latest=PC->Report==SecondPoint && PC->ReportUntil==Now+30.;
        PC->Dispatch.CloseSite(*PC,Now,30);
        const bool Restored=PC->Report==FirstPoint && FMath::IsNearlyEqual(PC->ReportUntil,Now+25.);
        PC->Dispatch.CloseSite(*PC,Now,29);
        UE_LOG(LogTemp,Display,TEXT("PRYORS_DISPATCH latest=%d restored=%d cleared=%d"),
            int32(Latest),int32(Restored),int32(PC->Report.IsZero() && PC->ReportUntil==0.));
    }
    if (Arg==TEXT("custody-first") || Arg==TEXT("custody-second"))
    {
        GM->Fall(ThiefPawn);
        GM->CityAction(OfficerPawn,0);
    }
    if (Arg==TEXT("custody-early") || Arg==TEXT("custody-retry")) GM->CityAction(OfficerPawn,0);
    if (Arg==TEXT("custody-helper") && ThiefPawn->InCustody())
    {
        // Reuse the third connection as an unrelated thief for the rescue.
        CivilPawn->Tags.AddUnique(TEXT("CustodyHelper"));
        auto* HelperState=CivilPawn->GetPlayerState<APryorsPlayerState>();
        HelperState->Profile=PryorsCity::Thief;
        HelperState->ForceNetUpdate();
        const FVector Away=(ThiefPawn->GetActorLocation()-OfficerPawn->GetActorLocation()).GetSafeNormal2D();
        const FVector Spot=ThiefPawn->GetActorLocation()+Away*135.+FVector(0,0,45);
        CivilPawn->StartLife(Spot,(-Away).Rotation());
        CivilPawn->GetController()->ClientSetRotation((-Away).Rotation(),true);
    }
    if (Arg==TEXT("custody-release") && CivilPawn->ActorHasTag(TEXT("CustodyHelper")))
    {
        CivilPawn->Tags.Remove(TEXT("CustodyHelper"));
        auto* HelperState=CivilPawn->GetPlayerState<APryorsPlayerState>();
        HelperState->Profile=PryorsCity::Civil;
        HelperState->ForceNetUpdate();
    }
    UE_LOG(LogTemp,Display,TEXT("PRYORS_CUSTODY step=%s now=%.6f until=%.6f down=%d out=%d officer=%d wanted=%d ready=%d funds=%d arrests=%d surrendered=%d range=%.1f ammo=%d can=%d kit=%d duty=%d points=%d pistol=%d rifle=%d desk=%.1f"),
        *Arg,Now,ThiefPawn->CustodyUntil,int32(ThiefPawn->Downed()),int32(ThiefPawn->Out()),
        int32(ThiefPawn->ArrestingOfficer.Get()==PC),int32(Suspect->IsWanted()),int32(PC->bHasBase),
        PC->Wallet.Credits+PC->CleanNotes,PC->Wallet.Arrests,int32(ThiefPawn->Surrendered()),
        FVector::Dist(ThiefPawn->GetActorLocation(),OfficerPawn->GetActorLocation()),ThiefPawn->Ammo(),int32(ThiefPawn->CanSurrender()),
        int32(PC->bPoliceKit),int32(OfficerPawn->GetPlayerState<APryorsPlayerState>()->bOnDuty),PC->DutyPoints,
        PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::AmmoBase+PryorsFieldGrid::PistolAmmo),
        PryorsFieldGrid::Units(PC->SeizablePack(),PryorsFieldGrid::AmmoBase+PryorsFieldGrid::RifleAmmo),
        FVector::Dist(OfficerPawn->GetActorLocation(),PryorsMaps::Dispatch(World)));
}
