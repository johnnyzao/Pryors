// Standalone fixture positions for Tests/corner_market.py. All interactions still go through input.
#if !UE_BUILD_SHIPPING
if (Verb==TEXT("grocer") && GS->Block && GS->Block->Shop.bLab && AdminMode() &&
    World->GetMapName()==TEXT("TestZone") && World->GetNetMode()==NM_Standalone &&
    HasAuthority() && IsLocalController() && GetPawn() &&
    FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    const FVector ShopOrigin=FPryorsBlock::Origin+FVector(-7500,-1100,0);
    if (Arg==TEXT("state"))
    {
        int32 Count=0, Full=0, Opened=0, Goods=0, Bottles=0;
        for (const auto& Entry:GS->Block->TownFurniture)
            if (const auto* Fixture=Entry.Get())
            {
                const FVector Offset=Fixture->GetActorLocation()-ShopOrigin;
                if (FMath::Abs(Offset.X)>580 || FMath::Abs(Offset.Y)>430) continue;
                ++Count;
                Full+=Fixture->Stock.Num()>0;
                Opened+=Fixture->FurnitureState!=0;
                if (Fixture->HeistSite==-12)
                {
                    Goods+=Fixture->Stock.Num();
                    for (const auto& Item:Fixture->Stock) Bottles+=Item.Kind==112;
                }
                UE_LOG(LogTemp,Display,TEXT("GROCER_OBJECT name=%s x=%.0f y=%.0f z=%.0f items=%d state=%d"),
                    *Fixture->Title,Offset.X,Offset.Y,Offset.Z,Fixture->Stock.Num(),int32(Fixture->FurnitureState));
            }
        const FVector Loc=GetPawn()->GetActorLocation()-ShopOrigin;
        UE_LOG(LogTemp,Display,TEXT("GROCER_CHECK x=%.0f y=%.0f z=%.0f count=%d full=%d open=%d stock=%d bottles=%d"),
            Loc.X,Loc.Y,Loc.Z,Count,Full,Opened,Goods,Bottles);
        return;
    }
    FVector Spot;
    FRotator Facing;
    if (Arg==TEXT("street")) { Spot=FVector(60,1080,100); Facing=FRotator(8,-94,0); }
    else if (Arg==TEXT("entry")) { Spot=FVector(-40,645,100); Facing=FRotator(-5,-90,0); }
    else if (Arg==TEXT("aisle")) { Spot=FVector(-40,168,100); Facing=FRotator(-8,-90,0); }
    else if (Arg==TEXT("return")) { Spot=FVector(0,-249,100); Facing=FRotator(-5,90,0); }
    else if (Arg==TEXT("cold")) { Spot=FVector(198,-182,100); Facing=FRotator(-7,-100,0); }
    else if (Arg==TEXT("till")) { Spot=FVector(265,80,100); Facing=FRotator(-12,0,0); }
    else if (Arg==TEXT("fridge")) { Spot=FVector(-407,-40,100); Facing=FRotator(-23,180,0); }
    else if (Arg==TEXT("atm")) { Spot=FVector(415,-320,100); Facing=FRotator(-22,-15,0); }
    else if (Arg==TEXT("shelf")) { Spot=FVector(-460,-250,100); Facing=FRotator(-21,-90,0); }
    else if (Arg==TEXT("shelf2")) { Spot=FVector(-260,-250,100); Facing=FRotator(-21,-90,0); }
    else if (Arg==TEXT("exit")) { Spot=FVector(-120,1030,100); Facing=FRotator(-4,-90,0); }
    else return;
    GetPawn()->SetActorLocation(ShopOrigin+Spot,false,nullptr,ETeleportType::TeleportPhysics);
    SetControlRotation(Facing);
    return;
}
#endif
