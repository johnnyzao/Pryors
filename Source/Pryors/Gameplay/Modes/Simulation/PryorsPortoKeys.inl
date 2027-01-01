// Credentials only exist for reserves actually built on this server.
// There are two independent physical copies. Complete round one before
// placing a spare. A spare can lead from a shop safe to a landmark.
void UPryorsPortoLoot::SeedKeys()
{
    UWorld& World=*GetWorld();
    if (World.GetNetMode()==NM_Client || !PryorsMaps::IsTwin(&World) || !KeySlots.IsEmpty()) return;
    TArray<uint8> Kinds;
    TArray<APryorsJewelleryCase*> Cups;
    for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
    {
        if (!It->RequiredKey || It->Stock.IsEmpty()) continue;
        if (It->TableKind==PryorsPortoFinds::Cup1987 || It->TableKind==PryorsPortoFinds::Cup2004)
            Cups.Add(*It);
        else Kinds.AddUnique(It->RequiredKey);
    }
    // Nothing has replicated yet. A damaged or obstructed bay must never
    // expose one year by itself, or cause a second draw at another table.
    if (Cups.Num()==2 && Cups[0]->TableKind!=Cups[1]->TableKind && Cups[0]->Stock[0].Id!=Cups[1]->Stock[0].Id)
        Kinds.AddUnique(Cups[0]->RequiredKey);
    else if (!Cups.IsEmpty())
    {
        for (auto* Cup:Cups) Cup->Destroy();
        UE_LOG(LogTemp,Error,TEXT("PORTO_LOOT incomplete stadium pair, check the reserved display"));
    }
    if (Kinds.IsEmpty()) return;
    for (int32 Round=0;Round<2;++Round)
    {
        for (int32 I=Kinds.Num()-1;I>0;--I) Kinds.Swap(I,FMath::RandRange(0,I));
        for (uint8 Kind:Kinds)
        {
            auto& Slot=KeySlots.AddDefaulted_GetRef();
            Slot.Kind=Kind;
            Slot.bStoreRoute=Round==1 && FMath::RandBool();
        }
    }
    RestockKeys();
    World.GetTimerManager().SetTimer(KeyTimer,this,&UPryorsPortoLoot::RestockKeys,4.f,true);
}

void UPryorsPortoLoot::RestockKeys()
{
    UWorld& World=*GetWorld();
    if (World.GetNetMode()==NM_Client) return;
    if (KeySlots.IsEmpty())
    {
        World.GetTimerManager().ClearTimer(KeyTimer);
        return;
    }
    bool bPending=false;
    for (auto& Slot:KeySlots)
    {
        if (Slot.Id)
        {
            const auto* Box=Slot.Box.Get();
            const auto* Home=Box ? Cast<APryorsHouse>(Box->GetOwner()) : nullptr;
            // Do not infer a pickup from a reconnect or an empty backpack.
            // A new furniture roll alone may replace an unclaimed copy.
            if (Home && Home->LootCycle==Slot.Cycle) continue;
            Slot.Id=0;
            Slot.Box.Reset();
        }
        bPending=true;
    }
    if (!bPending) return;

    TArray<APryorsFieldCache*> Homes, StoreSafes;
    for (TActorIterator<APryorsFieldCache> It(&World);It;++It)
    {
        if (It->FurnitureIndex<0 || It->FurnitureIndex>2 || !It->HoldsLoot() || It->FurnitureState!=0 ||
            It->OpeningUntil>0) continue;
        const auto* Home=Cast<APryorsHouse>(It->GetOwner());
        if (!Home || Home->SiteId<0 || Home->SiteId>=9 || Home->SiteId!=It->HeistSite ||
            Home->SiteStatus!=0 || !Home->LootCycle || Home->OriginalUnits.IsEmpty()) continue;
        if (Home->SiteId>=6)
        {
            if (It->FurnitureIndex==2 && BayHeists::ContainerAt(Home->SiteId,2).RequiredItem==
                BayHeists::FirstSafeKey+Home->SiteId-6) StoreSafes.Add(*It);
            continue;
        }
        if (It->FurnitureIndex>1) continue;
        if (BayHeists::ContainerAt(Home->SiteId,It->FurnitureIndex).RequiredItem) continue;
        Homes.Add(*It);
    }
    for (auto& Slot:KeySlots)
    {
        if (Slot.Id) continue;
        // Keep a direct route through a home. A full or absent safe falls back to a home.
        TArray<APryorsFieldCache*> Candidates=Homes;
        if (Slot.bStoreRoute) Candidates.Append(StoreSafes);
        for (int32 I=Candidates.Num()-1;I>0;--I) Candidates.Swap(I,FMath::RandRange(0,I));
        const auto Score=[&](const APryorsFieldCache& Box)
        {
            int32 Weight=Box.HeistSite>=6 ? -16 : 0;
            for (const auto& Other:KeySlots)
                if (Other.Id && Other.Box.IsValid() && Other.Box->GetOwner()==Box.GetOwner())
                    Weight+=(Other.Kind==Slot.Kind ? 1000 : 0)+16+(Other.Box.Get()==&Box ? 1 : 0);
            return Weight;
        };
        Candidates.StableSort([&](const APryorsFieldCache& A,const APryorsFieldCache& B){ return Score(A)<Score(B); });
        for (auto* Box:Candidates)
        {
            auto* Home=CastChecked<APryorsHouse>(Box->GetOwner());
            Box->FlushNetDormancy();
            if (!Home->AddEventLoot(Box->FurnitureIndex,Slot.Kind,1)) continue;
            Slot.Id=Box->Stock.Last().Id;
            Slot.Cycle=Home->LootCycle;
            Slot.Box=Box;
            Box->ForceNetUpdate();
#if !UE_BUILD_SHIPPING
            UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT key=%d id=%d house=%d drawer=%d"),
                int32(Slot.Kind),Slot.Id,Home->SiteId,Box->FurnitureIndex);
#endif
            break;
        }
    }
}

void UPryorsPortoLoot::ClaimKey(const APryorsFieldCache& Box,int32 Id)
{
    // A real withdrawal retires this copy, even if dropped, transferred or lost.
    KeySlots.RemoveAll([&](const FKeySlot& Slot){ return Slot.Id==Id && Slot.Box.Get()==&Box; });
}

void UPryorsPortoLoot::UnlockReserve(uint8 Kind)
{
    UWorld& World=*GetWorld();
    if (World.GetNetMode()==NM_Client || !PryorsPortoKeys::Find(Kind)) return;
    KeySlots.RemoveAll([Kind](const FKeySlot& Slot){ return Slot.Kind==Kind; });
    for (TActorIterator<APryorsJewelleryCase> It(&World);It;++It)
    {
        if (It->RequiredKey!=Kind) continue;
        It->FlushNetDormancy();
        It->RequiredKey=0;
        It->Title=PryorsFieldGrid::Describe(It->TableKind).Name;
        It->ForceNetUpdate();
    }
#if !UE_BUILD_SHIPPING
    UE_LOG(LogTemp,Display,TEXT("PORTO_LOOT unlocked=%d"),int32(Kind));
#endif
}
