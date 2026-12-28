// Isolated practice sessions only. All pickups, unlocks and searches use ordinary input.
if (Verb==TEXT("estate") && GS->Block && GS->Block->Shop.bLab && AdminMode() &&
    World->GetMapName()==TEXT("TestZone") && World->GetNetMode()==NM_Standalone &&
    HasAuthority() && IsLocalController() && FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    const FVector HouseOrigin=FPryorsBlock::Origin+FVector(5000,13200,0);
    const auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Runner) return;
    if (Arg.StartsWith(TEXT("state ")))
    {
        const FVector P=Runner->GetActorLocation()-HouseOrigin;
        int32 Total=0, Full=0, Opened=0;
        for (const auto& Entry:GS->Block->TownFurniture)
            if (const auto* Fixture=Entry.Get())
            {
                const FVector Offset=Fixture->GetActorLocation()-HouseOrigin;
                if (FMath::Abs(Offset.X)>2000 || FMath::Abs(Offset.Y)>1100) continue;
                ++Total;
                Full+=Fixture->Stock.Num()>0;
                Opened+=Fixture->FurnitureState!=0;
            }
        const FCollisionQueryParams Trace(NAME_None,false,Runner);
        const bool Blocked=World->LineTraceTestByChannel(HouseOrigin+FVector(0,-690,114),
            HouseOrigin+FVector(0,-490,114),ECC_Visibility,Trace);
        bool Locked=false;
        const auto* Portal=APryorsLegendaryEntrance::Nearby(*Runner);
        const TCHAR* Cue=Portal ? Portal->Prompt(*Runner,Locked) : TEXT("-");
        UE_LOG(LogTemp,Display,TEXT("PRYORS_HOUSE_Y seq=%s x=%.0f y=%.0f z=%.0f count=%d full=%d opened=%d key=%d blocked=%d locked=%d cue=%s end=1"),
            *Arg.Mid(6),P.X,P.Y,P.Z,Total,Full,Opened,int32(FieldCarries(PryorsFieldGrid::PurpleHouseKey)),int32(Blocked),int32(Locked),Cue);
        return;
    }
    TArray<FString> Parts;
    Arg.ParseIntoArrayWS(Parts);
    if (Parts.Num()!=6 && Parts.Num()!=3) return;
    for (int32 I=1;I<Parts.Num();++I) if (!Parts[I].IsNumeric()) return;
    const double X=FCString::Atod(*Parts[1]), Y=FCString::Atod(*Parts[2]);
    if (FMath::Abs(X)>2750 || Y < -3400 || Y > 1600) return;
    if (Parts.Num()==3 && Parts[0]==TEXT("walk"))
    {
        WalkingPawn=GetPawn();
        WalkGoal=HouseOrigin+FVector(X,Y,0);
        SetControlRotation((WalkGoal-Runner->GetActorLocation()).GetSafeNormal2D().Rotation());
        Key(EKeys::W,true);
    }
    else if (Parts.Num()==6 && Parts[0]==TEXT("pose"))
    {
        const double Z=FCString::Atod(*Parts[3]);
        if (Z<86 || Z>630) return;
        if (WalkingPawn.IsValid()) { WalkingPawn.Reset(); Key(EKeys::W,false); }
        GetPawn()->SetActorLocation(HouseOrigin+FVector(X,Y,Z),false,nullptr,ETeleportType::TeleportPhysics);
        SetControlRotation(FRotator(FCString::Atod(*Parts[5]),FCString::Atod(*Parts[4]),0));
    }
    return;
}
