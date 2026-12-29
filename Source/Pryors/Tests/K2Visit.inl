// Development probe on an isolated local Porto session. Use the normal input and inventory paths.
if (Verb==TEXT("k2") && PryorsMaps::IsTwin(World) && IsLocalController() &&
    FParse::Param(FCommandLine::Get(),TEXT("K2Visit")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    auto* Hall=APryorsMarket::Find(World,7);
    auto* Visitor=Cast<APryorsCharacter>(GetPawn());
    if (!Hall || !Visitor) return;
    const FTransform At=APryorsMarket::HallPose(World,7);
    const FVector Local=At.InverseTransformPosition(Visitor->GetActorLocation());
    const auto Face=[&](double Yaw) { SetControlRotation(FRotator(-6,At.Rotator().Yaw+Yaw,0)); };
    if (Arg.StartsWith(TEXT("state")))
    {
        const int32 Slot=APryorsMarket::Nearby(*Visitor);
        int32 Items=0;
        for (const auto& Item:FieldPack)
            if (PryorsFieldGrid::IsGrocery(Item.Kind)) Items+=Item.Count;
        FVector Eye;
        FRotator Rotation;
        GetPlayerViewPoint(Eye,Rotation);
        const double Side=(Eye-Visitor->GetActorLocation()).Dot(FRotator(0,Rotation.Yaw+90,0).Vector());
        UE_LOG(LogTemp,Display,TEXT("K2_CHECK %.0f %.0f %.0f %d %d %d %.0f"),Local.X,Local.Y,Local.Z,Hall->Remaining(),Slot==INDEX_NONE ? Slot : Slot-APryorsMarket::K2Base,Items,Side);
    }
    else if (Arg==TEXT("switch")) { Key(EKeys::N,true); Key(EKeys::N,false); }
    else if (Arg==TEXT("run")) Key(EKeys::LeftShift,true);
    else if (Arg==TEXT("stop")) Key(EKeys::LeftShift,false);
    else if (Arg==TEXT("in")) Face(-90);
    else if (Arg==TEXT("out")) Face(90);
    else if (Arg.StartsWith(TEXT("seek")))
    {
        const int32 Slot=FCString::Atoi(*Arg.Mid(4));
        if (Slot>=0 && Slot<APryorsMarket::Capacity(World,7))
        {
            FVector Eye;
            FRotator Rotation;
            GetPlayerViewPoint(Eye,Rotation);
            SetControlRotation((APryorsMarket::Focus(APryorsMarket::K2Base+Slot,World)-Eye).Rotation());
        }
    }
    else if (HasAuthority() && (World->GetNetMode()==NM_Standalone || World->GetNetMode()==NM_ListenServer))
    {
        if (Arg==TEXT("pair"))
        {
            for (TActorIterator<APryorsCharacter> It(World);It;++It)
                if (*It!=Visitor && It->IsPlayerControlled())
                    It->TeleportTo(At.TransformPosition(FVector(95,760,104)),At.Rotator()+FRotator(0,90,0));
        }
        else
        {
            FVector Spot;
            double Yaw=-90;
            if (Arg==TEXT("street")) Spot=FVector(-95,1500,104);
            else if (Arg==TEXT("inside")) { Spot=FVector(-95,760,104); Yaw=90; }
            else if (Arg==TEXT("cold")) Spot=FVector(88,-932,104);
            else if (Arg==TEXT("fruit")) Spot=FVector(510,1330,104);
            else if (Arg==TEXT("window")) { Spot=FVector(770,970,104); Yaw=90; }
            else if (Arg==TEXT("bay")) { Spot=FVector(-142,-667,104); Yaw=180; }
            else return;
            Visitor->TeleportTo(At.TransformPosition(Spot),At.Rotator()+FRotator(0,Yaw,0));
            Face(Yaw);
        }
    }
    return;
}
