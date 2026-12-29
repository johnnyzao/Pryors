// Development probe on an isolated local Porto session. Use the normal input and inventory paths.
if (Verb==TEXT("k1") && PryorsMaps::IsTwin(World) && IsLocalController() &&
    FParse::Param(FCommandLine::Get(),TEXT("K1Visit")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    auto* Hall=APryorsMarket::Find(World);
    auto* Visitor=Cast<APryorsCharacter>(GetPawn());
    if (!Hall || !Visitor) return;
    const FTransform At=APryorsMarket::HallPose(World);
    const FVector Local=At.InverseTransformPosition(Visitor->GetActorLocation());
    const auto Face=[&](double Yaw) { SetControlRotation(FRotator(-6,At.Rotator().Yaw+Yaw,0)); };
    if (Arg.StartsWith(TEXT("floor")) || Arg.StartsWith(TEXT("peer")))
    {
        APryorsCharacter* Subject=Visitor;
        if (Arg.StartsWith(TEXT("peer")))
        {
            if (!HasAuthority()) return;
            Subject=nullptr;
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=Visitor && It->IsPlayerControlled()) { Subject=*It; break; }
        }
        if (!Subject) return;
        const auto* Movement=Subject->GetCharacterMovement();
        const auto* Support=Subject->GetMovementBase();
        const FVector Point=At.InverseTransformPosition(Subject->GetActorLocation());
        UE_LOG(LogTemp,Display,TEXT("K1_FLOOR %.0f %.0f %.0f %d %d %d %s"),
            Point.X,Point.Y,Point.Z,int32(Movement->IsMovingOnGround() && Movement->CurrentFloor.IsWalkableFloor()),
            int32(Support && Support->GetOwner()==Hall),int32(Support && Support->IsNameStableForNetworking()),*GetNameSafe(Support));
    }
    else if (Arg.StartsWith(TEXT("state")))
    {
        const int32 Slot=APryorsMarket::Nearby(*Visitor);
        int32 Items=0;
        for (const auto& Item:FieldPack)
            if (PryorsFieldGrid::IsGrocery(Item.Kind)) Items+=Item.Count;
        FVector Eye;
        FRotator Rotation;
        GetPlayerViewPoint(Eye,Rotation);
        const double Side=(Eye-Visitor->GetActorLocation()).Dot(FRotator(0,Rotation.Yaw+90,0).Vector());
        UE_LOG(LogTemp,Display,TEXT("K1_CHECK %.0f %.0f %.0f %d %d %d %.0f"),Local.X,Local.Y,Local.Z,Hall->Remaining(),Slot,Items,Side);
    }
    else if (Arg==TEXT("switch")) { Key(EKeys::N,true); Key(EKeys::N,false); }
    else if (Arg==TEXT("run")) Key(EKeys::LeftShift,true);
    else if (Arg==TEXT("stop")) Key(EKeys::LeftShift,false);
    else if (Arg==TEXT("in")) Face(-90);
    else if (Arg==TEXT("out")) Face(90);
    else if (Arg.StartsWith(TEXT("seek")))
    {
        const int32 Slot=FCString::Atoi(*Arg.Mid(4));
        if (Slot>=0 && Slot<APryorsMarket::Capacity(World))
        {
            FVector Eye;
            FRotator Rotation;
            GetPlayerViewPoint(Eye,Rotation);
            SetControlRotation((APryorsMarket::Focus(Slot,World)-Eye).Rotation());
        }
    }
    else if (HasAuthority() && (World->GetNetMode()==NM_Standalone || World->GetNetMode()==NM_ListenServer))
    {
        if (Arg==TEXT("pair"))
        {
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=Visitor && It->IsPlayerControlled())
                    It->TeleportTo(At.TransformPosition(FVector(95,470,104)),At.Rotator()+FRotator(0,90,0));
        }
        else
        {
            FVector Spot;
            double Yaw=-90;
            if (Arg==TEXT("street")) Spot=FVector(-95,1250,104);
            else if (Arg==TEXT("inside")) { Spot=FVector(-95,470,104); Yaw=90; }
            else if (Arg==TEXT("cold")) Spot=FVector(-72,-660,104);
            else if (Arg==TEXT("fruit")) Spot=FVector(452,1080,104);
            else if (Arg==TEXT("window")) { Spot=FVector(1050,685,104); Yaw=90; }
            else if (Arg==TEXT("bay")) { Spot=FVector(-245,-57,104); Yaw=180; }
            else return;
            Visitor->TeleportTo(At.TransformPosition(Spot),At.Rotator()+FRotator(0,Yaw,0));
            Face(Yaw);
        }
    }
    return;
}
