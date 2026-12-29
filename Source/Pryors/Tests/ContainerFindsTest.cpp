#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Heists/ContainerFinds.h"
#include "PryorsFieldCache.h"
#include "Heists/PryorsHouse.h"
#include "EngineUtils.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/CommandLine.h"

namespace PryorsContainerFindsTest
{
    // Read the actual server inventory before the first interaction, including
    // the provenance ledger that a mission uses when a player takes a stack.
    static void CheckStock(UWorld* World)
    {
        TSet<int32> Sites,Ids,Kinds;
        int32 Errors=0,Goods=0;
        for (TActorIterator<APryorsFieldCache> It(World);It;++It)
        {
            const auto* Home=Cast<APryorsHouse>(It->GetOwner());
            if (!Home || Home->SiteId<15 || Home->SiteId>=25) continue;
            const int32 Site=Home->SiteId;
            if (Sites.Contains(Site)) ++Errors;
            Sites.Add(Site);
            BayHeists::StockGrid Grid{BayHeists::ContainerAt(Site,0).Cells};
            if (!Grid.Read(It->Stock,PryorsFieldGrid::Describe)) ++Errors;
            TSet<int32> Local;
            int32 Total=0,Notes=0;
            for (const auto& Item : It->Stock)
            {
                if (Ids.Contains(Item.Id) || Home->OriginalUnits.FindRef(Item.Id)!=Item.Count ||
                    !PryorsFieldGrid::Valid(Item.Kind)) ++Errors;
                Ids.Add(Item.Id);
                if (Item.Kind==PryorsFieldGrid::Cash) Notes+=Item.Count;
                else if (PryorsFieldGrid::IsValuable(Item.Kind))
                {
                    bool Allowed=false;
                    const auto Pool=BayHeists::Finds::Choices(Site,0);
                    for (int Kind : Pool.Goods) if (Kind==Item.Kind) Allowed=true;
                    const int32 Limit=PryorsFieldGrid::IsGrocery(Item.Kind) ? 3 : 1;
                    if (!Allowed || Local.Contains(Item.Kind) || Item.Count<1 || Item.Count>Limit ||
                        Item.Count>PryorsFieldGrid::StackLimit(Item.Kind) || PryorsFieldGrid::FencePrice(Item)<=0) ++Errors;
                    Local.Add(Item.Kind);
                    Kinds.Add(Item.Kind);
                    ++Goods;
                }
                Total+=PryorsFieldGrid::SaleValue(Item);
            }
            if (Total<300 || Total>900 || Notes*5<Total || Local.Num()>3) ++Errors;
        }
        UE_LOG(LogTemp,Display,TEXT("PRYORS_CONTAINER_FINDS sites=%d ids=%d goods=%d kinds=%d errors=%d"),
            Sites.Num(),Ids.Num(),Goods,Kinds.Num(),Errors);
    }

    static FDelayedAutoRegisterHelper Register(EDelayedRegisterRunPhase::EndOfEngineInit,[]()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("ContainerFindsTest")) ||
            !FParse::Param(FCommandLine::Get(),TEXT("unattended"))) return;
        static FDelegateHandle Handle;
        Handle=FWorldDelegates::OnWorldPostActorTick.AddLambda([](UWorld* World,ELevelTick,float)
        {
            if (!World || !World->IsGameWorld() || World->GetNetMode()==NM_Client ||
                !World->GetMapName().Contains(TEXT("PortoGaia")) || World->GetTimeSeconds()<2) return;
            FWorldDelegates::OnWorldPostActorTick.Remove(Handle);
            CheckStock(World);
        });
    });
}
#endif
