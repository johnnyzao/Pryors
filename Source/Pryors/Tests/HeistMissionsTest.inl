// Private test input stays in a separate process and an isolated probe save.
#if !UE_BUILD_SHIPPING
if (Verb==TEXT("privatequest") && GS->Block && World->GetNetMode()==NM_Standalone &&
    FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")) &&
    FParse::Param(FCommandLine::Get(),TEXT("multiprocess")) &&
    World->URL.GetOption(TEXT("Mission="),nullptr))
{
    auto* Self=Cast<APryorsCharacter>(GetPawn());
    auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
    if (!Self || !Mode) return;
    if (Arg==TEXT("fail")) Mode->Eliminate(Self);
    else if (Arg==TEXT("ferry"))
        Self->SetActorLocation(FPryorsBlock::Ferry,false,nullptr,ETeleportType::TeleportPhysics);
    else if (Arg.StartsWith(TEXT("target")))
    {
        const int32 Target=FCString::Atoi(*Arg.Mid(6));
        for (TActorIterator<APryorsCharacter> It(World);It;++It)
            if (It->BotNumber==Target && Target>0 && !It->Out())
            {
                FPryorsKillCredit Credit;
                Credit.Killer=Self;
                APryorsCharacter::RecordKill(**It,Credit);
                break;
            }
    }
    UE_LOG(LogTemp,Display,TEXT("PRIVATE_QUEST action=%s bots=%d ready=%d notes=%d pack=%d"),
        *Arg,GS->BotCount,int32(bFieldReady),int32(UsesNotes()),FieldPack.Num());
    return;
}
#endif
// Included in the Bay branch of APryorsPlayerController::Probe().
#if !UE_BUILD_SHIPPING
if (Verb==TEXT("missions") && !GS->Block && IsLocalController() &&
    FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")) &&
    FParse::Param(FCommandLine::Get(),TEXT("multiprocess")))
{
    TArray<FString> Tokens;
    Arg.ParseIntoArrayWS(Tokens);
    if (Tokens.Num()!=4) return;
    const int32 Seq=FCString::Atoi(*Tokens[0]);
    const FString& Op=Tokens[1];
    const int32 Id=FCString::Atoi(*Tokens[2]), Value=FCString::Atoi(*Tokens[3]);
    APryorsPlayerController* Subject=this;
    if (Id!=INDEX_NONE)
    {
        FString BindAddress;
        if (!HasAuthority() || World->GetNetMode()!=NM_ListenServer ||
            !FParse::Value(FCommandLine::Get(),TEXT("MULTIHOME="),BindAddress) || BindAddress!=TEXT("127.0.0.1")) return;
        Subject=nullptr;
        for (TActorIterator<APryorsPlayerController> It(World);It;++It)
        {
            const auto* Identity=It->GetPlayerState<APryorsPlayerState>();
            if (Identity && Identity->GetPlayerId()==Id) { Subject=*It; break; }
        }
    }
    if (!Subject) return;
    auto* IdentityState=Subject->GetPlayerState<APryorsPlayerState>();
    auto* Body=Cast<APryorsCharacter>(Subject->GetPawn());
    if (!IdentityState || !Body) return;
    auto* Board=Subject->FindComponentByClass<UHeistMissions>();
    if (!Board) return;
    bool Ok=Op==TEXT("read");
    if (Id==INDEX_NONE)
    {
        if (Op==TEXT("choose") && Value>=0 && Value<3) { Board->Choose(Value); Ok=true; }
        if (Op==TEXT("next")) { Board->NextOffers(); Ok=true; }
        if (Op==TEXT("cancel")) { Board->CancelMission(); Ok=true; }
    }
    else
    {
        if (Op==TEXT("salary") && IdentityState->Profile==PryorsCity::Police &&
            FParse::Param(FCommandLine::Get(),TEXT("SalaryTest")) && Subject->bHasBase)
        {
            Body->GetPlayerState<APryorsPlayerState>()->bOnDuty=true;
            Subject->Shift.PrepareTestBoundary();
            Ok=true;
        }
        if (Op==TEXT("fall") && !Body->Out())
        {
            World->GetAuthGameMode<APryorsGameMode>()->Eliminate(Body);
            Ok=Body->Out();
        }
        if (Op==TEXT("dispatch") || Op==TEXT("exchange"))
        {
            Ok=Body->SetActorLocation(Op==TEXT("exchange") ? PryorsMaps::Quay(World,0).TransformPosition(PryorsCity::Exchange-FVector(120,0,0)) :
                FTierThreeLayout::Pose(World,31).TransformPosition(FVector(0,-390,94)),false,nullptr,ETeleportType::TeleportPhysics);
            Body->ForceNetUpdate();
        }
        // Local listen-host fixture only. Skip travel, never issue mission credit.
        if (Op==TEXT("landmark") && PryorsMaps::IsTwin(World) && Value>0 && Value<100 &&
            FParse::Param(FCommandLine::Get(),TEXT("PortoMissionTest")))
        {
            const FName Marker(*FString::Printf(TEXT("PortoMission%02d"),Value));
            for (TActorIterator<AActor> It(World);It;++It)
                if (It->ActorHasTag(Marker))
                {
                    const FVector Point=It->GetActorLocation();
                    Ok=Body->TeleportTo(Point,Body->GetActorRotation()) &&
                        FVector::DistSquared(Body->GetActorLocation(),Point)<=FMath::Square(25.);
                    Body->ForceNetUpdate();
                    break;
                }
        }
        if (Op==TEXT("site") || Op==TEXT("deliver"))
        {
            for (TActorIterator<APryorsHouse> It(World);It;++It)
                if (It->SiteId==Value)
                {
                    const FVector Offset=Op==TEXT("site") ? FVector(300,180,76) : FVector(300,-640,75);
                    Ok=Body->SetActorLocation(It->SitePoint+PryorsMaps::Turn(World,Value,Offset),false,nullptr,ETeleportType::TeleportPhysics);
                    Body->ForceNetUpdate();
                    break;
                }
        }
    }
    // Preserve punctuation and spaces in replicated labels without ambiguous log fields.
    const auto Encode=[](const FString& Label)
    {
        FTCHARToUTF8 Bytes(*Label);
        return Bytes.Length() ? BytesToHex(reinterpret_cast<const uint8*>(Bytes.Get()),Bytes.Length()) : FString(TEXT("-"));
    };
    FString Offers;
    for (int32 Slot=0;Slot<3;++Slot)
        Offers+=FString::Printf(TEXT(" n%d=%s d%d=%s"),Slot,*Encode(Board->OfferName(Slot)),Slot,*Encode(Board->OfferDetail(Slot)));
    UE_LOG(LogTemp,Display,TEXT("MISSIONS seq=%d ok=%d pid=%d out=%d credits=%d duty=%.3f rejected=%d time=%.3f active=%s progress=%s%s deliveries=%d"),
        Seq,int32(Ok),IdentityState->GetPlayerId(),int32(Body->Out()),Subject->Wallet.Credits,Subject->Shift.Seconds(),int32(Subject->bVaultRejected),
        GS->GetServerWorldTimeSeconds(),*Encode(Board->ActiveName()),*Encode(Board->ProgressText()),*Offers,Subject->Wallet.Deliveries);
}
#endif
