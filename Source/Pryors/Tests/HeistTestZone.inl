// Inside Probe(), after HeistBank.inl. Never leave the practice world in legacy mode.
#include "CornerMarket.inl"
#include "MarketHall.inl"
#if !UE_BUILD_SHIPPING
// Standalone TestZone only. Move to a fixture, then let normal input and collision decide the result.
if (Verb==TEXT("pharmacy") && GS->Block && GS->Block->Shop.bLab && AdminMode() &&
    World->GetMapName()==TEXT("TestZone") && World->GetNetMode()==NM_Standalone &&
    HasAuthority() && IsLocalController() && FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    const FVector ShopOrigin=FPryorsBlock::Origin+FVector(10000,12800,0);
    if (Arg==TEXT("state"))
    {
        const FVector P=GetPawn()->GetActorLocation()-ShopOrigin;
        if (const auto* Visitor=Cast<APryorsCharacter>(GetPawn()))
        {
            const auto* TargetCache=APryorsFieldCache::Nearby(*Visitor);
            UE_LOG(LogTemp,Display,TEXT("PHARMACY_TARGET model=%d"),TargetCache ? -2-TargetCache->HeistSite : INDEX_NONE);
        }
        int32 Full=0, Opened=0, Items=0, Shown=0;
        for (const auto& Entry:GS->Block->TownFurniture)
            if (const auto* Fixture=Entry.Get())
            {
                const FVector Offset=Fixture->GetActorLocation()-ShopOrigin;
                if (FMath::Abs(Offset.X)>=1500 || FMath::Abs(Offset.Y)>=1350) continue;
                Full+=Fixture->Stock.Num()>0;
                Opened+=Fixture->FurnitureState!=0;
                const int32 Count=Fixture->Shown().Num();
                Items+=Fixture->Stock.Num();
                Shown+=Count;
                UE_LOG(LogTemp,Display,TEXT("PHARMACY_OBJECT model=%d x=%.1f y=%.1f items=%d state=%d shown=%d"),-2-Fixture->HeistSite,Offset.X,Offset.Y,Fixture->Stock.Num(),int32(Fixture->FurnitureState),Count);
            }
        UE_LOG(LogTemp,Display,TEXT("PHARMACY_HALL x=%.0f y=%.0f z=%.0f stocked=%d opened=%d items=%d shown=%d"),P.X,P.Y,P.Z,Full,Opened,Items,Shown);
        return;
    }
    FVector Spot;
    FRotator Facing;
    if (Arg==TEXT("street")) { Spot=FVector(255,-2370,101); Facing=FRotator(8,101,0); }
    else if (Arg==TEXT("entry")) { Spot=FVector(0,-1560,100); Facing=FRotator(0,90,0); }
    else if (Arg==TEXT("counter")) { Spot=FVector(0,50,100); Facing=FRotator(-7,90,0); }
    else if (Arg==TEXT("back")) { Spot=FVector(0,636,100); Facing=FRotator(-8,-90,0); }
    else if (Arg==TEXT("cabinet")) { Spot=FVector(492,641,100); Facing=FRotator(-15,90,0); }
    else if (Arg==TEXT("till")) { Spot=FVector(295.5,535,100); Facing=FRotator(-12,-90,0); }
    else if (Arg==TEXT("shelf")) { Spot=FVector(-1308,15.8,100); Facing=FRotator(-13,180,0); }
    else if (Arg==TEXT("window")) { Spot=FVector(481.1,-1171,100); Facing=FRotator(-15,90,0); }
    else if (Arg==TEXT("goods")) { Spot=FVector(340,280,100); Facing=FRotator(-11,90,0); }
    else if (Arg==TEXT("cart")) { Spot=FVector(958,635,100); Facing=FRotator(-15,90,0); }
    else if (Arg==TEXT("file")) { Spot=FVector(1064,1149,100); Facing=FRotator(-13,90,0); }
    else if (Arg==TEXT("drawers")) { Spot=FVector(1159,1156,100); Facing=FRotator(-15,90,0); }
    else return;
    GetPawn()->SetActorLocation(ShopOrigin+Spot,false,nullptr,ETeleportType::TeleportPhysics);
    SetControlRotation(Facing);
    return;
}
if (Verb==TEXT("testzonevault") && GS->Block && !GS->Block->Shop.bLab && !GS->bAlpha &&
    World->GetMapName()==TEXT("TestZone") && World->GetNetMode()==NM_Standalone &&
    HasAuthority() && IsLocalController() && PS->Profile==PryorsCity::Thief &&
    FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")) &&
    FParse::Param(FCommandLine::Get(),TEXT("multiprocess")))
{
    TArray<FString> Args;
    Arg.ParseIntoArrayWS(Args);
    auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
    auto* Runner=Cast<APryorsCharacter>(GetPawn());
    if (!Mode || !Runner || Args.Num()!=3 || !Args[0].IsNumeric()) return;
    const bool AtCard=Args[1]==TEXT("card");
    if ((!AtCard && Args[1]!=TEXT("vault")) || !Args[2].IsNumeric()) return;
    const int32 Choice=FCString::Atoi(*Args[2]);
    if (Choice<0 || Choice>3 || (AtCard && Choice)) return;

    const FVector Point=AtCard ? FPryorsBlock::Card : FPryorsBlock::Vault;
    Runner->SetActorLocation(Point+FVector(0,0,45),false,nullptr,ETeleportType::TeleportPhysics);
    const double Distance=FVector::Dist(Runner->GetActorLocation(),Point);
    const double Now=World->GetTimeSeconds();
    const bool Ready=Runner->OnFootNow() && Distance<=PryorsCity::Reach && Now>=NextAction;
    if (Ready) Mode->CityAction(Runner,Choice);
    UE_LOG(LogTemp,Display,TEXT("PRYORS_TESTZONE_VAULT seq=%s op=%s choice=%d ready=%d distance=%.1f lab=%d acted=%d card=%d wanted=%d seal=%d code=%d solved=%d locked=%d timeout=%.2f bag=%d me=%d owner=%d rev=%d end=1"),
        *Args[0],*Args[1],Choice,int32(Ready),Distance,int32(GS->Block->Shop.bLab),int32(NextAction>Now),
        int32(bCard),int32(PS->IsWanted()),int32(GS->bSealBroken),Cipher,Decoded,int32(GS->bLocked),
        FMath::Max(0.,double(Mode->BankTimeout)-Now),int32(Runner->HasCase()),PS->GetPlayerId(),GS->Carrier,GS->Revision);
    return;
}
#endif
