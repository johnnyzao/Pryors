// Dedicated editor fixture for Tests/progress_visit.py --transfer. Only the setup is synthetic.
#include "PryorsGameMode.h"
#include "PryorsInventoryTypes.h"

struct FProgressTransferTest
{
    TWeakObjectPtr<APryorsFieldCache> Cache;
    FString First;
    int32 Phase=0,Gun=0,Watch=0,Opening=0,Price=0;

    void Fail(const TCHAR* Where)
    {
        UE_LOG(LogTemp,Error,TEXT("PRYORS_TRANSFER failed phase=%d check=%s"),Phase,Where);
        Phase=-1;
    }

    template<class TVisits>
    void Step(UPryorsProgress& Progress,const TVisits& Visits)
    {
        using namespace PryorsInventory;
        using namespace PryorsFieldGrid;
        if (Phase<0) return;
        // A sale travels back to the menu immediately. Check its receipt on the client and the service.
        if (Phase==4)
        {
            if (Visits.IsEmpty())
            {
                UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER closed"));
                Phase=5;
            }
            return;
        }
        if (Visits.Num()==1 && First.IsEmpty())
        {
            First=Visits.CreateConstIterator().Value().Player;
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER first"));
        }
        if (Visits.Num()!=2) return;
        APryorsPlayerController *A=nullptr,*B=nullptr;
        for (const auto& Pair:Visits)
        {
            auto* PC=Pair.Key.Get();
            if (!PC || !PC->bHasBase || !PC->FieldReady()) return;
            (Pair.Value.Player==First ? A : B)=PC;
        }
        if (!A || !B) return Fail(TEXT("participants"));
        if (!Phase)
        {
            const FString Before=A->Wallet.Encode();
            const int32 CashBefore=A->PocketCash();
            if (UPryorsProgress::Of(A->GetWorld())!=&Progress || A->GiveBanknotes(500000)>=0 ||
                Before!=A->Wallet.Encode() || A->PocketCash()!=CashBefore)
                return Fail(TEXT("admin service isolation"));
        }
        auto* One=Cast<APryorsCharacter>(A->GetPawn());
        auto* Two=Cast<APryorsCharacter>(B->GetPawn());
        if (!One || !Two || !One->OnFootNow() || !Two->OnFootNow()) return;
        auto* World=One->GetWorld();
        const auto Owns=[](APryorsPlayerController& PC)
        {
            const auto Guns=PC.OnlineWeapons();
            return Guns.Num()==1 && Guns[0].Kind==WeaponBase && Guns[0].Level==1 &&
                Guns[0].Loaded==7 && Guns[0].Count==1;
        };
        if (Phase==5)
        {
            if (!A->OnlineWeapons().IsEmpty() || !Owns(*B) || A->FieldLootValue(false)!=450 ||
                B->FieldLootValue() || B->Wallet.Credits!=Opening+Price)
                return Fail(TEXT("readmission"));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER rejoined copies=1 loaded=7"));
            Phase=-1;
            return;
        }
        if (Phase==0)
        {
            auto* Mode=World->GetAuthGameMode<APryorsGameMode>();
            if (!Mode || !A->OnlineWeapons().IsEmpty() || !B->OnlineWeapons().IsEmpty()) return Fail(TEXT("initial"));
            Opening=B->Wallet.Credits;
            Gun=Mode->AllocateFieldItem();
            Watch=Mode->AllocateFieldItem();
            FPryorsFieldItem Rifle{Gun,WeaponBase,0,false};
            Rifle.Level=1;
            Rifle.Loaded=7;
            Cache=APryorsFieldCache::Create(*World,APryorsFieldCache::Person,
                One->GetActorLocation()+FVector(80,0,-85),TEXT("Transfer"),
                {Rifle,{Watch,PryorsFieldGrid::Watch,6,false},{Mode->AllocateFieldItem(),Silk,12,false}});
            if (!Cache.IsValid() || !Cache->CanReach(*One)) return Fail(TEXT("setup"));
            Cache->SetFurnitureState(1);
            A->ServerFieldAccess(1,uint8(EMode::Loot),Cache.Get());
            if (!Cache->IsHidden(Gun)) return Fail(TEXT("reveal"));
            A->ServerFieldMove(1,Gun,uint8(EZone::Pack),INDEX_NONE);
            if (A->FindCarried(Gun) || Cache->Stock.Num()!=3) return Fail(TEXT("hidden"));
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER hidden preserved"));
            Phase=1;
            return;
        }
        if (Phase<=3 && !Cache.IsValid()) return Fail(TEXT("cache"));
        if (Phase==1)
        {
            if (Cache->IsHidden(Gun) || Cache->IsHidden(Watch) || Cache->IsHidden(Cache->Stock.Last().Id)) return;
            const FVector Start=One->GetActorLocation();
            One->SetActorLocation(Start+FVector(600,0,0),false,nullptr,ETeleportType::TeleportPhysics);
            if (Cache->CanReach(*One)) return Fail(TEXT("distance"));
            A->ServerFieldMove(1,Gun,uint8(EZone::Pack),INDEX_NONE);
            if (A->FindCarried(Gun) || Cache->Stock.Num()!=3) return Fail(TEXT("reach"));
            One->SetActorLocation(Start,false,nullptr,ETeleportType::TeleportPhysics);
            A->ServerFieldAccess(2,uint8(EMode::Loot),Cache.Get());
            for (const int32 Id:{Gun,Watch}) A->ServerFieldMove(2,Id,uint8(EZone::Pack),INDEX_NONE);
            if (!Owns(*A) || !A->FindCarried(Watch) || Cache->Stock.Num()!=1) return Fail(TEXT("pickup"));
            Progress.Save();
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER pickup copies=1 reach=closed"));
            Phase=2;
            return;
        }
        if (Phase==2)
        {
            for (const int32 Id:{Gun,Watch}) A->ServerFieldMove(2,Id,uint8(EZone::External),INDEX_NONE);
            A->ServerFieldAccess(3,0,nullptr);
            if (A->FindCarried(Gun) || A->FindCarried(Watch) || Cache->Stock.Num()!=3) return Fail(TEXT("deposit"));
            Two->SetActorLocation(One->GetActorLocation()+FVector(160,0,0),false,nullptr,ETeleportType::TeleportPhysics);
            B->ServerFieldAccess(4,uint8(EMode::Loot),Cache.Get());
            for (const int32 Id:{Gun,Watch}) B->ServerFieldMove(4,Id,uint8(EZone::Pack),INDEX_NONE);
            B->ServerFieldAccess(5,0,nullptr);
            if (!Owns(*B) || !B->FindCarried(Gun) || !B->FindCarried(Watch) || Cache->Stock.Num()!=1 ||
                !A->OnlineWeapons().IsEmpty() || B->FieldLootValue(false)!=950 || B->Wallet.Credits!=Opening)
                return Fail(TEXT("handoff"));
            Progress.Save();
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER handoff copies=1 loaded=7"));
            Phase=3;
            return;
        }
        if (Phase==3)
        {
            // Start at the validated crossing's storage boundary. The river geometry is tested separately.
            if (Cache->Stock.Num()!=1 || Cache->Stock[0].Kind!=Silk ||
                !PryorsHomeStore::StoreCargo(A->Wallet,Cache->Stock[0])) return Fail(TEXT("storage"));
            Cache->Stock.Reset();
            A->bRiverLeaving=true;
            Progress.SaveDeparture(*A);
            Price=B->FieldLootValue();
            Two->SetActorLocation(PryorsMaps::Exchange(World,Two->GetActorLocation()),false,nullptr,ETeleportType::TeleportPhysics);
            UE_LOG(LogTemp,Display,TEXT("PRYORS_TRANSFER dock price=%d"),Price);
            Phase=4;
            return;
        }
    }
};
