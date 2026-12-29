#include "K1Visit.inl"
#include "K2Visit.inl"
#include "K3Visit.inl"
// Standalone TestZone only. Set a view, then leave targeting and transfers to normal Use input.
if (Verb==TEXT("mart") && GS->Block && GS->Block->Shop.bLab && AdminMode() &&
    World->GetMapName()==TEXT("TestZone") && World->GetNetMode()==NM_Standalone &&
    HasAuthority() && IsLocalController() && GetPawn() &&
    FParse::Param(FCommandLine::Get(),TEXT("HeistTest")) &&
    FParse::Param(FCommandLine::Get(),TEXT("unattended")))
{
    auto* Hall=APryorsMarket::Find(World);
    auto* Visitor=Cast<APryorsCharacter>(GetPawn());
    if (!Hall || !Visitor) return;
    const FVector Origin=APryorsMarket::Centre();
    if (Arg==TEXT("state"))
    {
        const int32 Slot=APryorsMarket::Nearby(*Visitor);
        const int32 Kind=Slot==INDEX_NONE ? -1 : APryorsMarket::Kind(Slot);
        int32 InBag=0, Value=0, Opened=0, Registers=0, Machines=0;
        for (const auto& Item:FieldPack)
            if (PryorsFieldGrid::IsGrocery(Item.Kind))
            {
                InBag+=Item.Count;
                Value+=PryorsFieldGrid::SaleValue(Item);
            }
        for (const auto& Entry:GS->Block->TownFurniture)
            if (const auto* Fixture=Entry.Get())
            {
                const FVector Offset=Fixture->GetActorLocation()-Origin;
                if (FMath::Abs(Offset.X)>1800 || FMath::Abs(Offset.Y)>1500) continue;
                Registers+=Fixture->GlassModel()==9;
                Machines+=Fixture->GlassModel()==13;
                Opened+=Fixture->FurnitureState!=0;
            }
        const FVector Loc=Visitor->GetActorLocation()-Origin;
        UE_LOG(LogTemp,Display,TEXT("HALL_CHECK x=%.0f y=%.0f z=%.0f stock=%d slot=%d kind=%d bag=%d value=%d tills=%d cash=%d open=%d"),
            Loc.X,Loc.Y,Loc.Z,Hall->Remaining(),Slot,Kind,InBag,Value,Registers,Machines,Opened);
        return;
    }
    if (Arg.StartsWith(TEXT("seek")))
    {
        const int32 Slot=FCString::Atoi(*Arg.Mid(4));
        if (Slot>=0 && Slot<APryorsMarket::Capacity())
        {
            FVector Eye;
            FRotator Rotation;
            GetPlayerViewPoint(Eye,Rotation);
            SetControlRotation((APryorsMarket::Focus(Slot)-Eye).Rotation());
        }
        return;
    }
    FVector Spot;
    FRotator Facing;
    if (Arg==TEXT("street")) { Spot=FVector(0,-2970,104); Facing=FRotator(7,90,0); }
    else if (Arg==TEXT("door")) { Spot=FVector(0,-1730,104); Facing=FRotator(-5,90,0); }
    else if (Arg==TEXT("inside")) { Spot=FVector(0,-990,104); Facing=FRotator(-5,90,0); }
    else if (Arg==TEXT("cross")) { Spot=FVector(1100,150,104); Facing=FRotator(-7,178,0); }
    else if (Arg==TEXT("return")) { Spot=FVector(0,1150,104); Facing=FRotator(-4,-90,0); }
    else if (Arg==TEXT("bay")) { Spot=FVector(148,-493,104); Facing=FRotator(-10,0,0); }
    else if (Arg==TEXT("cold")) { Spot=FVector(-28,1275,104); Facing=FRotator(-12,90,0); }
    else if (Arg==TEXT("window")) { Spot=FVector(-512,-1285,104); Facing=FRotator(-17,-90,0); }
    else if (Arg==TEXT("fruit")) { Spot=FVector(434,-1710,104); Facing=FRotator(-26,90,0); }
    else if (Arg==TEXT("produce")) { Spot=FVector(-520,-774,104); Facing=FRotator(-24,-90,0); }
    // Each fixed camera position accounts for the right shoulder's 60 cm lateral offset.
    else if (Arg==TEXT("till")) { Spot=FVector(655,-950,104); Facing=FRotator(-12,180,0); }
    else if (Arg==TEXT("atm")) { Spot=FVector(1575,-1230,104); Facing=FRotator(-23,0,0); }
    else return;
    Visitor->SetActorLocation(Origin+Spot,false,nullptr,ETeleportType::TeleportPhysics);
    SetControlRotation(Facing);
    return;
}
